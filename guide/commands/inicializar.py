import json
from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from guide.models import Evaluation, Evidence, Family, Item, Organization, Section, Standard
from guide.services import start_evaluation


DEMO_USER = "docente"
DEMO_PASSWORD = "ISO-Guia-Demo-29110!"
DATA = Path(__file__).resolve().parents[2] / "data"


class Command(BaseCommand):
    help = "Carga el catálogo inicial y los grupos de acceso. --demo agrega datos ficticios."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        dataset = json.loads((DATA / "catalogo.json").read_text(encoding="utf-8"))
        family, _ = Family.objects.get_or_create(name=dataset["family"]["name"], defaults=dataset["family"])
        standards = {}
        for order, node in enumerate(dataset["standards"], start=1):
            details = {key: val for key, val in node.items() if key not in {"sections", "related", "slug", "iso"}}
            details.update(family=family, order=order, official_url=f"https://www.iso.org/standard/{node['iso']}.html")
            details["contents"] = "\n".join(details["contents"])
            standard, created = Standard.objects.get_or_create(slug=node["slug"], defaults=details)
            standards[node["slug"]] = (standard, created)
            if created:
                self.add_checklist(standard, node["sections"])
        for node in dataset["standards"]:
            standard, created = standards[node["slug"]]
            if created:
                standard.related.set(standards[slug][0] for slug in node["related"])

        group, _ = Group.objects.get_or_create(name="Evaluador")
        group.permissions.add(Permission.objects.get(content_type__app_label="guide", codename="change_evaluation"))
        Group.objects.get_or_create(name="Consultor")
        if options["demo"]:
            self.add_demo(group, standards)
        self.stdout.write(self.style.SUCCESS(f"Catálogo disponible: {len(standards)} partes y grupos de acceso creados."))

    def add_checklist(self, standard, sections):
        if sections == "basic":
            sections = json.loads((DATA / "perfil-basico.json").read_text(encoding="utf-8"))
        for order, (process, code, title, items) in enumerate(sections, start=1):
            section = Section.objects.create(standard=standard, process=process, code=code, title=title, order=order)
            Item.objects.bulk_create([
                Item(section=section, code=item_code, statement=statement, expected=expected, role=role, order=index)
                for index, (item_code, statement, expected, role) in enumerate(items, start=1)
            ])

    def add_demo(self, group, standards):
        user, created = get_user_model().objects.get_or_create(username=DEMO_USER, defaults={"first_name": "Docente de prueba"})
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=["password"])
            user.groups.add(group)
        org, created = Organization.objects.get_or_create(name="Nodo Andino (ejemplo)", defaults={"team_size": 8, "profile": "Básico"})
        if not created:
            return
        for slug, weeks_ago, pattern in (
            ("29110-5-1-2", 2, ("C", "P", "NC", "NA", "C", "NC")),
            ("29110-5-1-2", 0, ("C", "C", "P", "C", "NC", "NA", "C")),
            ("29110-1-1", 0, ("C", "C", "C", "P", "C")),
            ("29110-5-4", 0, ("NC", "P", "NC", "NA", "P")),
        ):
            standard = standards[slug][0]
            evaluation = start_evaluation(standard, org, user)
            stamp = timezone.now() - timedelta(weeks=weeks_ago)
            for index, answer in enumerate(evaluation.responses.all()):
                answer.value = pattern[index % len(pattern)]
                answer.responsible = answer.role.split(",")[0]
                answer.date = timezone.localdate(stamp)
                answer.observation = {"C": "Se observó el producto en el caso ficticio.", "NA": "Fuera del alcance del ejercicio.",
                                      "P": "El producto existe como borrador.", "NC": "Producto pendiente en el caso ficticio."}[answer.value]
                if answer.value == "P":
                    answer.improvement = f"Revisar y aprobar {answer.expected.lower()}."
                elif answer.value == "NC":
                    answer.improvement = f"Preparar {answer.expected.lower()} y asignar fecha de revisión."
                answer.save(update_fields=["value", "responsible", "date", "observation", "improvement"])
                if answer.value == "C" and index == 0:
                    Evidence.objects.create(response=answer, kind=Evidence.Kind.FILE, filename="evidencia-ficticia.txt",
                                            description="Muestra ficticia para la demostración",
                                            payload=f"Simulación académica de {answer.expected}.".encode())
            Evaluation.objects.filter(pk=evaluation.pk).update(started_at=stamp, closed_at=stamp)
