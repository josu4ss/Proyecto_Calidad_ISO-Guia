from io import BytesIO

from django.db.models import Prefetch
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import Evidence
from .services import grouped_results, response_choices, summarize


def plain_row(sheet, values):
    sheet.append(values)
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"
        cell.alignment = Alignment(vertical="top", wrap_text=True)


def header(sheet, values):
    plain_row(sheet, values)
    for cell in sheet[sheet.max_row]:
        cell.fill = PatternFill("solid", fgColor="1C4237")
        cell.font = Font(color="FFFFFF", bold=True)


def widths(sheet, values):
    for number, width in enumerate(values, start=1):
        sheet.column_dimensions[get_column_letter(number)].width = width


def evaluation_workbook(evaluation):
    answers = list(evaluation.responses.prefetch_related(Prefetch("evidence", queryset=Evidence.objects.defer("payload"))))
    score = summarize((a.value for a in answers), evaluation.scoring_scheme)
    labels = dict(response_choices(evaluation.scoring_scheme))
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Resumen"
    header(summary, ["ISO-Guía", "Reporte de autoevaluación"])
    for pair in (
        ("Organización", evaluation.organization_name), ("Perfil objetivo", evaluation.organization_profile),
        ("Tamaño del equipo", evaluation.organization_team_size), ("Norma", evaluation.standard_code),
        ("Título", evaluation.standard_title), ("Edición del catálogo", evaluation.standard_edition),
        ("Base de la lista", evaluation.checklist_basis or "Lista académica de la edición indicada"),
        ("Responsable de evaluación", evaluation.evaluator_name),
        ("Inicio", timezone.localtime(evaluation.started_at).strftime("%d/%m/%Y %H:%M")),
        ("Cierre", timezone.localtime(evaluation.closed_at).strftime("%d/%m/%Y %H:%M") if evaluation.closed_at else "Borrador"),
        ("Fecha de exportación", timezone.localdate()), ("Cumplimiento", score.display), ("Estado", score.state),
        ("Ítems evaluados", score.evaluated), ("Total de ítems", score.total),
        ("Ítems excluidos", score.excluded), ("Brechas", score.gaps),
        ("Alcance", "Autoevaluación académica"),
    ):
        plain_row(summary, pair)
    widths(summary, [30, 65, 20, 20])
    header(summary, ["Proceso", "Estado", "Cumplimiento", "Ítems evaluados"])
    for process in grouped_results(answers, evaluation.scoring_scheme):
        result = process["score"]
        plain_row(summary, [process["name"], result.state, result.display, result.evaluated])

    sheet = workbook.create_sheet("Respuestas")
    header(sheet, ["Proceso", "Apartado", "Ítem", "Enunciado", "Evidencia esperada", "Resultado", "Responsable",
                   "Fecha", "Observación", "Acción de mejora", "Evidencias"])
    for a in answers:
        plain_row(sheet, [a.process, f"{a.section_code} {a.section_title}", a.code, a.statement, a.expected,
                          labels.get(a.value, "Sin evaluar"), a.responsible, a.date, a.observation, a.improvement,
                          "\n".join(f"{e.description + ' · ' if e.description else ''}{e.url or e.filename}"
                                    for e in a.evidence.all())])
    widths(sheet, [28, 38, 14, 68, 34, 24, 27, 14, 44, 44, 60])
    sheet.auto_filter.ref = sheet.dimensions
    sheet.freeze_panes = "D2"
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream
