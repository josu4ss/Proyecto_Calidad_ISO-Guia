import json
import re
from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from guide.models import Evaluation, Evidence, Family, Item, Organization, Section, Standard
from guide.services import start_evaluation


DEMO_USER = "docente"
DEMO_PASSWORD = "ISO-Guia-Demo-29110!"
DEMO_CONSULTOR_USER = "consultor"
DEMO_CONSULTOR_PASSWORD = "ISO-Guia-Consulta-29110!"
DEMO_ADMIN_USER = "admin-demo"
DEMO_ADMIN_PASSWORD = "ISO-Guia-Admin-Demo!"
DATA = Path(__file__).resolve().parents[2] / "data"


class Command(BaseCommand):
    help = "Carga el catálogo inicial y los grupos de acceso. --demo agrega datos ficticios."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true")
        parser.add_argument("--catalog", help="Ruta a un JSON de familia para importar o sincronizar.")
        parser.add_argument("--check", action="store_true", help="Valida el catálogo sin modificar datos.")
        parser.add_argument("--sync", action="store_true", help="Actualiza metadatos y agrega apartados/ítems; no elimina datos.")

    @transaction.atomic
    def handle(self, *args, **options):
        path = Path(options["catalog"]).expanduser() if options.get("catalog") else DATA / "catalogo.json"
        try:
            dataset = json.loads(path.read_text(encoding="utf-8"))
            self.validate_dataset(dataset)
        except (OSError, json.JSONDecodeError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            raise CommandError(f"Catálogo inválido: {exc}") from exc
        if options["check"]:
            self.stdout.write(self.style.SUCCESS(f"Catálogo válido: {dataset['family']['name']} ({len(dataset['standards'])} normas)."))
            return
        family_data = dataset["family"]
        family, family_created = Family.objects.get_or_create(name=family_data["name"], defaults=family_data)
        if (options["sync"] or not family.document_types) and not family_created:
            for key, value in family_data.items():
                setattr(family, key, value)
            family.save()
        standards = {}
        for order, node in enumerate(dataset["standards"], start=1):
            details = {key: val for key, val in node.items() if key not in {"sections", "related", "slug", "iso"}}
            details.update(family=family, order=order)
            if "official_url" not in details and node.get("iso"):
                details["official_url"] = f"https://www.iso.org/standard/{node['iso']}.html"
            if isinstance(details.get("contents"), list):
                details["contents"] = "\n".join(details["contents"])
            details.setdefault("scoring_scheme", {})
            standard, created = Standard.objects.get_or_create(slug=node["slug"], defaults=details)
            standards[node["slug"]] = (standard, created)
            if options["sync"] and not created:
                for key, value in details.items():
                    setattr(standard, key, value)
                standard.save()
            if created or options["sync"]:
                self.add_checklist(standard, node["sections"], sync=options["sync"])
        for node in dataset["standards"]:
            standard, _ = standards[node["slug"]]
            if options["sync"] or not standard.related.exists():
                standard.related.set(standards[slug][0] for slug in node.get("related", []))

        group, _ = Group.objects.get_or_create(name="Evaluador")
        group.permissions.add(Permission.objects.get(content_type__app_label="guide", codename="change_evaluation"))
        Group.objects.get_or_create(name="Consultor")
        if options["demo"]:
            self.add_demo(group, standards)
        self.stdout.write(self.style.SUCCESS(f"Catálogo disponible: {len(standards)} partes y grupos de acceso creados."))

    def validate_dataset(self, dataset):
        if not isinstance(dataset, dict) or not isinstance(dataset.get("family"), dict):
            raise ValueError("se requiere un objeto family.")
        family = dataset["family"]
        if not family.get("name") or not isinstance(dataset.get("standards"), list) or not dataset["standards"]:
            raise ValueError("se requieren nombre de familia y lista standards no vacía.")
        types = family.get("document_types", [])
        if not types:
            raise ValueError("family.document_types requiere al menos una categoría.")
        if not isinstance(types, list) or any(not isinstance(entry, dict) for entry in types):
            raise ValueError("document_types debe ser una lista de objetos.")
        keys = [entry.get("key") for entry in types]
        if len(keys) != len(set(keys)) or any(not key or len(key) > 40 or not re.fullmatch(r"[a-z0-9_-]+", key)
                                                or not entry.get("label") for key, entry in zip(keys, types)):
            raise ValueError("document_types debe tener claves únicas y rótulos.")
        slugs, code_editions = set(), set()
        for standard in dataset["standards"]:
            if not isinstance(standard, dict):
                raise ValueError("cada norma debe ser un objeto.")
            required = ("slug", "code", "title", "edition", "kind", "purpose", "introduction",
                        "audience", "profiles", "contents", "access")
            missing = [field for field in required if field not in standard]
            if missing:
                raise ValueError(f"{standard.get('slug', 'norma')}: faltan {', '.join(missing)}.")
            code_edition = (standard["code"], standard["edition"])
            if standard["slug"] in slugs or code_edition in code_editions:
                raise ValueError("slug y combinación código/edición deben ser únicos dentro de la familia.")
            slugs.add(standard["slug"]); code_editions.add(code_edition)
            if keys and standard["kind"] not in keys:
                raise ValueError(f"{standard['code']}: kind no existe en document_types.")
            if not standard.get("official_url") and not standard.get("iso"):
                raise ValueError(f"{standard['code']}: se requiere official_url o iso.")
            if standard.get("iso") and not re.fullmatch(r"\d+", str(standard["iso"])):
                raise ValueError(f"{standard['code']}: iso debe contener solo dígitos.")
            if standard.get("official_url") and not re.match(r"^https?://", standard["official_url"], re.IGNORECASE):
                raise ValueError(f"{standard['code']}: official_url debe usar HTTP o HTTPS.")
            sections = standard.get("sections")
            if sections == "basic":
                sections = json.loads((DATA / "perfil-basico.json").read_text(encoding="utf-8"))
            if not isinstance(sections, list) or not sections:
                raise ValueError(f"{standard['code']}: sections debe ser una lista no vacía.")
            section_codes = set()
            for section in sections:
                if not isinstance(section, (list, dict)) or (len(section) < 4 if isinstance(section, list) else
                        not all(key in section for key in ("process", "code", "title", "items"))):
                    raise ValueError(f"{standard['code']}: formato de apartado inválido.")
                entries = section[3] if isinstance(section, list) else section["items"]
                section_code = section[1] if isinstance(section, list) else section["code"]
                if section_code in section_codes:
                    raise ValueError(f"{standard['code']}: código de apartado repetido: {section_code}.")
                section_codes.add(section_code)
                if not entries:
                    raise ValueError(f"{standard['code']}: apartado sin ítems.")
                item_codes = set()
                for item in entries:
                    if not isinstance(item, list) or len(item) != 4:
                        raise ValueError(f"{standard['code']}: cada ítem requiere [code, statement, expected, role].")
                    if item[0] in item_codes:
                        raise ValueError(f"{standard['code']}: ítem repetido {item[0]} en el apartado {section_code}.")
                    item_codes.add(item[0])
            scheme = standard.get("scoring_scheme") or {}
            if scheme:
                responses = scheme.get("responses", [])
                if len(responses) < 2 or len({r.get("code") for r in responses}) != len(responses):
                    raise ValueError(f"{standard['code']}: scoring_scheme.responses inválido.")
                if any(not re.fullmatch(r"[A-Za-z0-9_-]{1,2}", r["code"]) or "weight" not in r or "label" not in r for r in responses):
                    raise ValueError(f"{standard['code']}: cada respuesta requiere código corto, rótulo y peso.")
                if any(float(r["weight"]) < 0 for r in responses):
                    raise ValueError(f"{standard['code']}: los pesos deben ser positivos o cero.")
                if not any(not r.get("excluded") and float(r["weight"]) > 0 for r in responses):
                    raise ValueError(f"{standard['code']}: el esquema debe tener una respuesta con peso positivo.")
                if not scheme.get("thresholds"):
                    raise ValueError(f"{standard['code']}: scoring_scheme.thresholds es obligatorio.")
                if any(not 0 <= float(t["minimum"]) <= 100 or not t.get("label") for t in scheme["thresholds"]):
                    raise ValueError(f"{standard['code']}: los umbrales deben estar entre 0 y 100 y tener rótulo.")
        for standard in dataset["standards"]:
            unknown = set(standard.get("related", [])) - slugs
            if unknown:
                raise ValueError(f"{standard['code']}: referencias relacionadas desconocidas: {', '.join(sorted(unknown))}.")

    def add_checklist(self, standard, sections, sync=False):
        if sections == "basic":
            sections = json.loads((DATA / "perfil-basico.json").read_text(encoding="utf-8"))
        for order, row in enumerate(sections, start=1):
            process, code, title, items = ((row["process"], row["code"], row["title"], row["items"])
                                           if isinstance(row, dict) else row)
            section, _ = Section.objects.update_or_create(standard=standard, code=code,
                defaults={"process": process, "title": title, "order": order})
            for index, (item_code, statement, expected, role) in enumerate(items, start=1):
                Item.objects.update_or_create(section=section, code=item_code,
                    defaults={"statement": statement, "expected": expected, "role": role, "order": index})

    def add_demo(self, group, standards):
        User = get_user_model()
        user, created = User.objects.get_or_create(username=DEMO_USER, defaults={"first_name": "Docente de prueba"})
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=["password"])
        user.groups.add(group)

        consultant_group, _ = Group.objects.get_or_create(name="Consultor")
        consultant, created = User.objects.get_or_create(
            username=DEMO_CONSULTOR_USER, defaults={"first_name": "Consultor de prueba"},
        )
        if created:
            consultant.set_password(DEMO_CONSULTOR_PASSWORD)
            consultant.save(update_fields=["password"])
        consultant.groups.add(consultant_group)

        administrator, created = User.objects.get_or_create(
            username=DEMO_ADMIN_USER,
            defaults={"first_name": "Administrador de prueba", "is_staff": True, "is_superuser": True},
        )
        if created:
            administrator.set_password(DEMO_ADMIN_PASSWORD)
            administrator.save(update_fields=["password"])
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
