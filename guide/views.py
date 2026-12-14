from collections import defaultdict
from decimal import Decimal
from functools import wraps
from io import BytesIO
from unicodedata import combining, normalize

from django.contrib import messages
from django.contrib.auth.decorators import login_required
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
from .services import grouped_results, response_choices, scoring_scheme, start_evaluation, summarize, summarize_mixed


def is_evaluator(user):
    return (user.is_authenticated and not user.is_staff and not user.is_superuser and
            user.groups.filter(name="Evaluador").exists() and user.has_perm("guide.change_evaluation"))


def evaluator_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not is_evaluator(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


def catalog_family(families, value):
    if value and value.isdecimal() and len(value) < 12:
        return next((family for family in families if family.pk == int(value)), None)
    return next((family for family in families if family.name == "ISO/IEC 29110"), families[0] if families else None)


def selected_catalog_family(request, families):
    requested = request.GET.get("familia")
    family = catalog_family(families, requested) if requested else None
    if family is None:
        remembered = request.session.get("catalog_family_id")
        family = next((candidate for candidate in families if candidate.pk == remembered), None)
    if family is None:
        family = catalog_family(families, None)
    if family:
        request.session["catalog_family_id"] = family.pk
    return family


def search_text(value):
    return "".join(char for char in normalize("NFD", value.casefold()) if not combining(char))


@require_safe
def library(request):
    families = list(Family.objects.all())
    family = selected_catalog_family(request, families)
    query = request.GET.get("q", "").strip()[:120]
    standards = list(Standard.objects.filter(family=family, active=True))
    words = search_text(query).split()
    groups = {entry["key"]: {"label": entry["label"], "standards": []}
              for entry in (family.document_types if family else [])}
    for standard in standards:
        searchable = search_text(" ".join((standard.code, standard.title, standard.introduction, standard.profiles,
                                           standard.contents, standard.audience, standard.purpose)))
        if all(word in searchable for word in words) and standard.kind in groups:
            groups[standard.kind]["standards"].append(standard)
    return render(request, "guide/library.html", {"families": families, "family": family, "query": query,
                  "groups": groups, "total": len(standards), "found": sum(len(g["standards"]) for g in groups.values())})


@require_safe
def family_map(request):
    families = list(Family.objects.all())
    family = selected_catalog_family(request, families)
    standards = list(Standard.objects.filter(family=family, active=True))
    groups = [{"label": entry["label"], "standards": [standard for standard in standards if standard.kind == entry["key"]]}
              for entry in (family.document_types if family else [])]
    return render(request, "guide/map.html", {"family": family, "groups": groups})


@require_safe
def standard_detail(request, slug):
    standard = get_object_or_404(Standard.objects.select_related("family"), slug=slug, active=True)
    request.session["catalog_family_id"] = standard.family_id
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
    return [{"evaluation": evaluation, "score": summarize((a.value for a in evaluation.responses.all()), evaluation.scoring_scheme)}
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
        by_process_evaluation = defaultdict(list)
        for answer in answers:
            by_evaluation[answer.evaluation_id].append(answer.value)
            by_process_evaluation[(answer.process, answer.evaluation_id)].append(answer.value)
        context.update(
            score=summarize_mixed((by_evaluation[e.pk], e.scoring_scheme) for e in latest.values()),
            rows=[{"evaluation": e, "score": summarize(by_evaluation[e.pk], e.scoring_scheme)} for e in latest.values()],
            processes=[{"name": process, "score": summarize_mixed(
                (values, next(e.scoring_scheme for e in latest.values() if e.pk == evaluation_id))
                for (name, evaluation_id), values in by_process_evaluation.items() if name == process)}
                for process in dict.fromkeys(name for name, _ in by_process_evaluation)],
            gaps=[answer for answer in answers if any(
                entry["code"] == answer.value and not entry.get("excluded") and
                Decimal(str(entry.get("weight", 0))) < max(
                    Decimal(str(row.get("weight", 0))) for row in scoring_scheme(answer.evaluation.scoring_scheme)["responses"]
                    if not row.get("excluded"))
                for entry in scoring_scheme(answer.evaluation.scoring_scheme)["responses"])],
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
    return not evaluation.closed_at and is_evaluator(request.user)


@login_required
@require_safe
def evaluation_detail(request, pk):
    evaluation = get_object_or_404(Evaluation.objects.select_related("standard", "organization"), pk=pk)
    responses = list(evaluation.responses.prefetch_related(Prefetch("evidence", queryset=Evidence.objects.defer("payload"))))
    labels = dict(response_choices(evaluation.scoring_scheme))
    for answer in responses:
        answer.value_label = labels.get(answer.value, "Sin evaluar")
    return render(request, "guide/evaluation.html", {"evaluation": evaluation, "choices": response_choices(evaluation.scoring_scheme),
                  "score": summarize((a.value for a in responses), evaluation.scoring_scheme),
                  "processes": list(grouped_results(responses, evaluation.scoring_scheme)),
                  "can_edit": editable(request, evaluation)})


@evaluator_required
@require_POST
@transaction.atomic
def evaluation_close(request, pk):
    evaluation = get_object_or_404(Evaluation, pk=pk)
    if evaluation.closed_at:
        return redirect("evaluation", pk=pk)
    responses = evaluation.responses.all()
    score = summarize(responses.values_list("value", flat=True), evaluation.scoring_scheme)
    if score.evaluated < score.total:
        messages.error(request, "Marca todos los ítems antes de cerrar la evaluación.")
    elif score.percentage == 100 and responses.filter(
        value__in=[entry["code"] for entry in scoring_scheme(evaluation.scoring_scheme)["responses"]
                   if not entry.get("excluded") and Decimal(str(entry.get("weight", 0))) == max(
                       Decimal(str(row.get("weight", 0))) for row in scoring_scheme(evaluation.scoring_scheme)["responses"]
                       if not row.get("excluded"))], evidence__isnull=True).exists():
        messages.error(request, "Adjunta evidencia en cada ítem con puntuación máxima antes de cerrar al 100 %.")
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
        if value not in {code for code, _ in response_choices(answer.evaluation.scoring_scheme)}:
            return HttpResponseBadRequest("Resultado inválido.")
        answer.value = value
        answer.date = timezone.localdate()
        answer.save(update_fields=["value", "date"])
        label = dict(response_choices(answer.evaluation.scoring_scheme)).get(value, value)
        messages.success(request, f"{answer.code}: {label}.")
        return redirect(answer_url(answer))
    form = ResponseForm(request.POST or None, request.FILES or None, instance=answer,
                        scoring_scheme=answer.evaluation.scoring_scheme)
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
