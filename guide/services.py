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
    percentage_value: Decimal | None = None
    state_value: str | None = None

    @property
    def applicable(self):
        return self.total - self.excluded

    @property
    def percentage(self):
        if self.percentage_value is not None:
            return self.percentage_value
        if not self.applicable:
            return None
        return Decimal(self.units * 50) / self.applicable

    @property
    def display(self):
        if self.percentage is None:
            return "—" if self.total else "0 %"
        rounded = self.percentage.quantize(Decimal("0.01"))
        if self.percentage_value is None and rounded == 100 and self.units != 2 * self.applicable:
            return ">99,99 %"
        if self.percentage_value is None and rounded == 0 and self.units:
            return "<0,01 %"
        return f"{rounded:f}".rstrip("0").rstrip(".").replace(".", ",") + " %"

    @property
    def bar_value(self):
        return f"{self.percentage or 0:.4f}"

    @property
    def state(self):
        if self.state_value is not None:
            return self.state_value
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


DEFAULT_SCHEME = {
    "responses": [
        {"code": "C", "label": "Cumple", "weight": 1, "excluded": False},
        {"code": "P", "label": "Cumple parcialmente", "weight": 0.5, "excluded": False},
        {"code": "NC", "label": "No cumple", "weight": 0, "excluded": False},
        {"code": "NA", "label": "No aplica", "weight": 0, "excluded": True},
    ],
    "thresholds": [
        {"minimum": 0, "label": "En inicio"}, {"minimum": 40, "label": "En progreso"},
        {"minimum": 80, "label": "Casi conforme"}, {"minimum": 100, "label": "Conforme"},
    ],
    "unstarted_label": "No iniciado", "excluded_label": "No aplica",
}


def scoring_scheme(value=None):
    scheme = value or DEFAULT_SCHEME
    responses = scheme.get("responses", DEFAULT_SCHEME["responses"])
    return {**DEFAULT_SCHEME, **scheme, "responses": responses,
            "thresholds": scheme.get("thresholds", DEFAULT_SCHEME["thresholds"])}


def response_choices(value=None):
    return [(entry["code"], entry["label"]) for entry in scoring_scheme(value)["responses"]]


def summarize(values, scheme=None):
    scheme = scoring_scheme(scheme)
    counts = Counter(values)
    count = sum(counts.values())
    if scheme == DEFAULT_SCHEME:
        return Score(count, count - counts[""], counts["NA"], counts["C"] * 2 + counts["P"],
                     counts["P"] + counts["NC"])
    definitions = {entry["code"]: entry for entry in scheme["responses"]}
    excluded = sum(amount for code, amount in counts.items() if definitions.get(code, {}).get("excluded"))
    applicable = count - excluded
    maximum = sum(Decimal(str(entry.get("weight", 0))) * counts.get(entry["code"], 0)
                  for entry in scheme["responses"] if not entry.get("excluded"))
    weight_max = max((Decimal(str(entry.get("weight", 0))) for entry in scheme["responses"]
                      if not entry.get("excluded")), default=0)
    denom = applicable * weight_max
    percent = maximum * 100 / denom if denom else None
    thresholds = sorted(scheme["thresholds"], key=lambda entry: float(entry["minimum"]))
    state = scheme["unstarted_label"] if count == 0 else scheme["excluded_label"] if not applicable else thresholds[0]["label"]
    if percent is not None:
        for threshold in thresholds:
            if percent >= Decimal(str(threshold["minimum"])):
                state = threshold["label"]
    gaps = sum(amount for code, amount in counts.items()
               if code in definitions and not definitions[code].get("excluded") and
               Decimal(str(definitions[code].get("weight", 0))) < weight_max)
    return Score(count, count-counts[""], excluded, 0, gaps, percent, state)


def summarize_mixed(groups):
    """Combine evaluations with different instruments by their normalized item percentages."""
    scores = [summarize(values, scheme) for values, scheme in groups]
    total = sum(score.total for score in scores)
    evaluated = sum(score.evaluated for score in scores)
    excluded = sum(score.excluded for score in scores)
    applicable = sum(score.applicable for score in scores)
    percent = (sum((score.percentage or Decimal(0)) * score.applicable for score in scores) / applicable
               if applicable else None)
    if not evaluated:
        state = "No iniciado"
    elif not applicable:
        state = "No aplica"
    elif percent == 100:
        state = "Conforme"
    elif percent >= 80:
        state = "Casi conforme"
    elif percent >= 40:
        state = "En progreso"
    else:
        state = "En inicio"
    return Score(total, evaluated, excluded, 0, sum(score.gaps for score in scores), percent, state)


def grouped_results(responses, scheme=None):
    """Group ordered snapshot rows by process and activity."""
    processes = {}
    for answer in responses:
        processes.setdefault(answer.process, []).append(answer)
    for process, answers in processes.items():
        sections = []
        for (code, title), rows in groupby(answers, lambda row: (row.section_code, row.section_title)):
            sections.append({"code": code, "title": title, "answers": list(rows)})
        yield {"name": process, "sections": sections, "score": summarize((a.value for a in answers), scheme)}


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
        scoring_scheme=scoring_scheme(standard.scoring_scheme),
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
