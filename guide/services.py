from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from itertools import groupby

from django.db import transaction

from .models import Evaluation, Item, Response


@dataclass(frozen=True)
class Score:
    total: int
    evaluated: int
    excluded: int
    units: int
    gaps: int

    @property
    def applicable(self):
        return self.total - self.excluded

    @property
    def percentage(self):
        if not self.applicable:
            return None
        return Decimal(self.units * 50) / self.applicable

    @property
    def display(self):
        if self.percentage is None:
            return "—" if self.total else "0 %"
        rounded = self.percentage.quantize(Decimal("0.01"))
        if rounded == 100 and self.units != 2 * self.applicable:
            return ">99,99 %"
        if rounded == 0 and self.units:
            return "<0,01 %"
        return f"{rounded:f}".rstrip("0").rstrip(".").replace(".", ",") + " %"

    @property
    def bar_value(self):
        return f"{self.percentage or 0:.4f}"

    @property
    def state(self):
        if not self.evaluated:
            return "No iniciado"
        if not self.applicable:
            return "No aplica"
        if self.units == 2 * self.applicable:
            return "Conforme"
        if self.units * 50 >= self.applicable * 80:
            return "Casi conforme"
        if self.units * 50 >= self.applicable * 40:
            return "En progreso"
        return "En inicio"


def summarize(values):
    counts = Counter(values)
    count = sum(counts.values())
    return Score(count, count - counts[""], counts["NA"], counts["C"] * 2 + counts["P"],
                 counts["P"] + counts["NC"])


def grouped_results(responses):
    """Group ordered snapshot rows by process and activity."""
    processes = {}
    for answer in responses:
        processes.setdefault(answer.process, []).append(answer)
    for process, answers in processes.items():
        sections = []
        for (code, title), rows in groupby(answers, lambda row: (row.section_code, row.section_title)):
            sections.append({"code": code, "title": title, "answers": list(rows)})
        yield {"name": process, "sections": sections, "score": summarize(a.value for a in answers)}


@transaction.atomic
def start_evaluation(standard, organization, evaluator):
    existing = Evaluation.objects.filter(standard=standard, organization=organization, closed_at=None).first()
    if existing:
        return existing
    items = list(Item.objects.filter(section__standard=standard).select_related("section").order_by(
        "section__order", "section__code", "order", "code",
    ))
    if not items:
        raise ValueError("Esta norma aún no tiene ítems de verificación.")
    evaluation = Evaluation.objects.create(
        organization=organization, standard=standard, evaluator=evaluator,
        evaluator_name=evaluator.get_full_name() or evaluator.get_username(),
        standard_code=standard.code, standard_title=standard.title, standard_edition=standard.edition,
        checklist_basis=standard.checklist_basis,
        organization_name=organization.name, organization_profile=organization.profile,
        organization_team_size=organization.team_size,
    )
    Response.objects.bulk_create([
        Response(evaluation=evaluation, item=item, process=item.section.process, section_code=item.section.code,
                 section_title=item.section.title, code=item.code, statement=item.statement, expected=item.expected,
                 role=item.role, order=order)
        for order, item in enumerate(items, start=1)
    ])
    return evaluation
