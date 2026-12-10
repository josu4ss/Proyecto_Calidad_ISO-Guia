from collections import defaultdict
from io import BytesIO
from unicodedata import combining, normalize

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Prefetch
from django.http import FileResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST, require_safe

from .forms import OrganizationForm, ResponseForm
from .models import Evaluation, Evidence, Family, Organization, Response, Standard
from .reports import evaluation_workbook
from .services import grouped_results, start_evaluation, summarize


def evaluator_required(view):
    return login_required(permission_required("guide.change_evaluation", raise_exception=True)(view))


def catalog_family(families, value):
    if value and value.isdecimal() and len(value) < 12:
        return next((family for family in families if family.pk == int(value)), None)
    return families[0] if families else None


def search_text(value):
    return "".join(char for char in normalize("NFD", value.casefold()) if not combining(char))


@require_safe
def library(request):
    families = list(Family.objects.all())
    family = catalog_family(families, request.GET.get("familia"))
    query = request.GET.get("q", "").strip()[:120]
    standards = list(Standard.objects.filter(family=family, active=True))
    words = search_text(query).split()
    groups = {code: {"label": label, "standards": []} for code, label in Standard.Kind.choices}
    for standard in standards:
        searchable = search_text(" ".join((standard.code, standard.title, standard.introduction, standard.profiles,
                                           standard.contents, standard.audience, standard.purpose)))
        if all(word in searchable for word in words):
            groups[standard.kind]["standards"].append(standard)
    return render(request, "guide/library.html", {"families": families, "family": family, "query": query,
                  "groups": groups, "total": len(standards), "found": sum(len(g["standards"]) for g in groups.values())})


@require_safe
def family_map(request):
    families = list(Family.objects.all())
    family = catalog_family(families, request.GET.get("familia"))
    standards = list(Standard.objects.filter(family=family, active=True))
    groups = [{"label": label, "standards": [standard for standard in standards if standard.kind == kind]}
              for kind, label in Standard.Kind.choices]
    return render(request, "guide/map.html", {"family": family, "groups": groups})


@require_safe
def standard_detail(request, slug):
    standard = get_object_or_404(Standard.objects.select_related("family"), slug=slug, active=True)
    organization = None
    history = []
    if request.user.is_authenticated:
        organizations = list(Organization.objects.all())
        organization = selected_organization(request, organizations)
        if organization:
            history = evaluation_history(Evaluation.objects.filter(organization=organization, standard=standard)[:20])
    else:
        organizations = []
    return render(request, "guide/standard.html", {"standard": standard, "organizations": organizations,
                  "organization": organization, "history": history, "related": standard.related.filter(active=True),
                  "contents": standard.contents.splitlines()})


def selected_organization(request, organizations):
    requested = request.GET.get("organizacion", "")
    return next((org for org in organizations if str(org.pk) == requested), organizations[0] if organizations else None)


def evaluation_history(evaluations):
    evaluations = evaluations.prefetch_related(Prefetch("responses", queryset=Response.objects.only("evaluation", "value", "order")))
    return [{"evaluation": evaluation, "score": summarize(a.value for a in evaluation.responses.all())}
            for evaluation in evaluations]


@login_required
@require_safe
def dashboard(request):
    organizations = list(Organization.objects.all())
    organization = selected_organization(request, organizations)
    context = {"organizations": organizations, "organization": organization}
    if organization:
        evaluations = list(Evaluation.objects.filter(organization=organization).select_related("standard__family"))
        latest = {}
        for evaluation in evaluations:
            latest.setdefault(evaluation.standard_id, evaluation)
        answers = list(Response.objects.filter(evaluation__in=latest.values()).select_related("evaluation__standard"))
        by_evaluation = defaultdict(list)
        by_process = defaultdict(list)
        for answer in answers:
            by_evaluation[answer.evaluation_id].append(answer.value)
            by_process[answer.process].append(answer.value)
        context.update(
            score=summarize(answer.value for answer in answers),
            rows=[{"evaluation": e, "score": summarize(by_evaluation[e.pk])} for e in latest.values()],
            processes=[{"name": process, "score": summarize(values)} for process, values in by_process.items()],
            gaps=[answer for answer in answers if answer.value in (Response.Value.PARTIAL, Response.Value.FAILS)],
            history=evaluation_history(Evaluation.objects.filter(organization=organization, closed_at__isnull=False)
                                       .order_by("-closed_at", "-pk")[:12]),
            catalog_count=Standard.objects.filter(active=True).count(),
            unevaluated=Standard.objects.filter(active=True).exclude(pk__in=latest),
        )
    return render(request, "guide/dashboard.html", context)


@evaluator_required
def organization_create(request):
    form = OrganizationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        org = form.save()
        messages.success(request, "Organización registrada.")
        return redirect(reverse("dashboard", query={"organizacion": org.pk}))
    return render(request, "guide/organization.html", {"form": form})


@evaluator_required
@require_POST
def evaluation_start(request, slug):
    standard = get_object_or_404(Standard, slug=slug, active=True)
    org_id = request.POST.get("organization", "")
    if not (org_id.isdecimal() and len(org_id) < 12):
        return HttpResponseBadRequest("Selecciona una organización válida.")
    organization = get_object_or_404(Organization, pk=org_id)
    try:
        evaluation = start_evaluation(standard, organization, request.user)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("standard", slug=slug)
    return redirect("evaluation", pk=evaluation.pk)


def editable(request, evaluation):
    return not evaluation.closed_at and request.user.has_perm("guide.change_evaluation")


@login_required
@require_safe
def evaluation_detail(request, pk):
    evaluation = get_object_or_404(Evaluation.objects.select_related("standard", "organization"), pk=pk)
    responses = list(evaluation.responses.prefetch_related(Prefetch("evidence", queryset=Evidence.objects.defer("payload"))))
    return render(request, "guide/evaluation.html", {"evaluation": evaluation, "choices": Response.Value.choices,
                  "score": summarize(a.value for a in responses), "processes": list(grouped_results(responses)),
                  "can_edit": editable(request, evaluation)})


@evaluator_required
@require_POST
@transaction.atomic
def evaluation_close(request, pk):
    evaluation = get_object_or_404(Evaluation, pk=pk)
    if evaluation.closed_at:
        return redirect("evaluation", pk=pk)
    responses = evaluation.responses.all()
    score = summarize(responses.values_list("value", flat=True))
    if score.evaluated < score.total:
        messages.error(request, "Marca todos los ítems antes de cerrar la evaluación.")
    elif score.state == "Conforme" and responses.filter(value="C", evidence__isnull=True).exists():
        messages.error(request, "Adjunta evidencia en cada ítem conforme antes de cerrar al 100 %.")
    else:
        evaluation.closed_at = timezone.now()
        evaluation.save(update_fields=["closed_at"])
        messages.success(request, "Evaluación cerrada y guardada en el historial.")
    return redirect("evaluation", pk=pk)


def answer_url(answer):
    return reverse("evaluation", args=[answer.evaluation_id], fragment=f"item-{answer.pk}")


@evaluator_required
def response_edit(request, pk):
    if request.method == "POST":
        with transaction.atomic():
            return response_form(request, pk)
    return response_form(request, pk)


def response_form(request, pk):
    answer = get_object_or_404(Response.objects.select_related("evaluation"), pk=pk)
    if not editable(request, answer.evaluation):
        raise PermissionDenied
    if request.method == "POST" and "quick" in request.POST:
        value = request.POST["quick"]
        if value not in Response.Value.values:
            return HttpResponseBadRequest("Resultado inválido.")
        answer.value = value
        answer.date = timezone.localdate()
        answer.save(update_fields=["value", "date"])
        messages.success(request, f"{answer.code}: {answer.get_value_display()}.")
        return redirect(answer_url(answer))
    form = ResponseForm(request.POST or None, request.FILES or None, instance=answer)
    if request.method == "POST" and form.is_valid():
        form.save()
        file = form.cleaned_data["file"]
        link = form.cleaned_data["link"]
        description = form.cleaned_data["description"]
        if file:
            Evidence.objects.create(response=answer, kind=Evidence.Kind.FILE, filename=file.name,
                                    payload=file.read(), description=description)
        elif link:
            Evidence.objects.create(response=answer, kind=Evidence.Kind.LINK, url=link, description=description)
        messages.success(request, "Respuesta guardada.")
        return redirect(answer_url(answer))
    return render(request, "guide/response.html", {"answer": answer, "form": form,
                  "evidences": answer.evidence.defer("payload")})


@login_required
@require_safe
def evidence_download(request, pk):
    evidence = get_object_or_404(Evidence, pk=pk, kind=Evidence.Kind.FILE)
    return FileResponse(BytesIO(evidence.payload), as_attachment=True, filename=evidence.filename,
                        content_type="application/octet-stream")


@evaluator_required
@require_POST
@transaction.atomic
def evidence_delete(request, pk):
    evidence = get_object_or_404(Evidence.objects.select_related("response__evaluation").defer("payload"), pk=pk)
    if not editable(request, evidence.response.evaluation):
        raise PermissionDenied
    answer_id = evidence.response_id
    evidence.delete()
    messages.success(request, "Evidencia eliminada.")
    return redirect("response_edit", pk=answer_id)


@login_required
@require_safe
def evaluation_export(request, pk):
    evaluation = get_object_or_404(Evaluation, pk=pk)
    return FileResponse(evaluation_workbook(evaluation), as_attachment=True,
                        filename=f"evaluacion-{evaluation.pk}-{slugify(evaluation.standard_code)}.xlsx")
