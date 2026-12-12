from decimal import Decimal
from io import BytesIO, StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from .models import Evaluation, Item, Organization, Standard
from .services import start_evaluation, summarize


class ScoringTests(SimpleTestCase):
    def test_weighted_score_with_exclusions_and_pending_items(self):
        score = summarize(["C", "P", "NC", "NA", ""])
        self.assertEqual(score.percentage, Decimal("37.5"))
        self.assertEqual((score.applicable, score.evaluated, score.gaps, score.state), (4, 4, 2, "En inicio"))

    def test_special_cases_and_exact_boundaries(self):
        cases = [
            (["", ""], "No iniciado", "0 %"), (["NC"], "En inicio", "0 %"),
            (["NA", "NA"], "No aplica", "—"), ([], "No iniciado", "0 %"),
            (["C"] * 39 + ["P"] + ["NC"] * 60, "En inicio", "39,5 %"),
            (["C"] * 2 + ["NC"] * 3, "En progreso", "40 %"),
            (["C"] * 79 + ["P"] + ["NC"] * 20, "En progreso", "79,5 %"),
            (["C"] * 4 + ["NC"], "Casi conforme", "80 %"),
            (["C"] * 99 + ["P"], "Casi conforme", "99,5 %"),
            (["C", "NA"], "Conforme", "100 %"),
        ]
        for values, state, display in cases:
            with self.subTest(state=state, display=display):
                score = summarize(values)
                self.assertEqual(score.state, state)
                self.assertEqual(score.display, display)


class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("inicializar", stdout=StringIO())
        cls.evaluator = get_user_model().objects.create_user("qa", password="Seguro-Prueba-92!", first_name="QA")
        cls.evaluator.groups.add(Group.objects.get(name="Evaluador"))
        cls.reader = get_user_model().objects.create_user("consulta", password="Consulta-Prueba-92!")
        cls.reader.groups.add(Group.objects.get(name="Consultor"))
        cls.admin = get_user_model().objects.create_superuser("admin-test", password="Admin-Prueba-92!")
        cls.standard = Standard.objects.get(slug="29110-1-1")
        cls.org = Organization.objects.create(name="Equipo prueba", team_size=3, profile="Básico")

    def test_catalog_content_and_accent_insensitive_search(self):
        self.assertEqual(Standard.objects.count(), 14)
        self.assertEqual(Item.objects.filter(section__standard__slug="29110-5-1-2").count(), 67)
        self.assertFalse(any(s.sections.count() < 1 or Item.objects.filter(section__standard=s).count() < 5
                             for s in Standard.objects.all()))
        self.assertContains(self.client.get(reverse("library"), {"q": "5-4 agil"}), "Guía de desarrollo ágil")
        response = self.client.get(reverse("family_map"))
        for standard in Standard.objects.all():
            url = reverse("standard", args=[standard.slug])
            self.assertContains(response, url)
            self.assertContains(self.client.get(url), standard.official_url)

    def test_login_role_and_csrf(self):
        self.assertRedirects(self.client.get(reverse("dashboard")), "/entrar/?next=/tablero/")
        self.assertEqual(self.client.post(reverse("login"), {"username": "qa", "password": "Seguro-Prueba-92!"}).status_code, 302)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        secured = Client(enforce_csrf_checks=True)
        secured.force_login(self.evaluator)
        self.assertEqual(secured.post(reverse("evaluation_start", args=[self.standard.slug]),
                                      {"organization": self.org.pk}).status_code, 403)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(reverse("evaluation_start", args=[self.standard.slug]),
                                          {"organization": self.org.pk}).status_code, 403)
        self.assertEqual(self.client.get(reverse("organization_create")).status_code, 403)

    def test_two_step_checklist_evidence_and_export(self):
        self.client.force_login(self.evaluator)
        start = reverse("evaluation_start", args=[self.standard.slug])
        self.client.post(start, {"organization": self.org.pk})
        evaluation = Evaluation.objects.get()
        self.assertRedirects(self.client.post(start, {"organization": self.org.pk}), reverse("evaluation", args=[evaluation.pk]))
        self.assertEqual(Evaluation.objects.count(), 1)
        answer = evaluation.responses.first()
        edit = reverse("response_edit", args=[answer.pk])
        self.assertEqual(self.client.post(edit, {"quick": "NC"}).status_code, 302)
        answer.refresh_from_db()
        self.assertEqual(answer.value, "NC")
        result = self.client.post(edit, {"value": "P", "file": SimpleUploadedFile("demo.txt", b"prueba"),
                                         "description": "Archivo de prueba", "date": "2026-11-25",
                                         "improvement": "Preparar acta", "responsible": "=2+2"})
        self.assertEqual(result.status_code, 302)
        answer.refresh_from_db()
        self.assertEqual(answer.improvement, "Preparar acta")
        evidence = answer.evidence.get()
        download = self.client.get(reverse("evidence_download", args=[evidence.pk]))
        self.assertEqual(b"".join(download.streaming_content), b"prueba")
        self.assertIn("attachment", download.headers["Content-Disposition"])
        self.assertContains(self.client.get(reverse("dashboard")), "Preparar acta")
        result = self.client.get(reverse("evaluation_export", args=[evaluation.pk]))
        workbook = load_workbook(BytesIO(b"".join(result.streaming_content)))
        self.assertEqual(workbook["Respuestas"]["G2"].value, "=2+2")
        self.assertEqual(workbook["Respuestas"]["G2"].data_type, "s")
        self.client.force_login(self.reader)
        self.assertContains(self.client.get(reverse("evaluation", args=[evaluation.pk])), "Archivo de prueba")
        self.assertEqual(self.client.post(edit, {"quick": "C"}).status_code, 403)

    def test_closing_preserves_checklist_and_requires_evidence_for_full_score(self):
        evaluation = start_evaluation(self.standard, self.org, self.evaluator)
        self.client.force_login(self.evaluator)
        close = reverse("evaluation_close", args=[evaluation.pk])
        self.client.post(close)
        evaluation.refresh_from_db()
        self.assertIsNone(evaluation.closed_at)
        evaluation.responses.update(value="C", date=timezone.localdate())
        self.client.post(close)
        evaluation.refresh_from_db()
        self.assertIsNone(evaluation.closed_at)
        for answer in evaluation.responses.all():
            edit = reverse("response_edit", args=[answer.pk])
            self.client.post(edit, {"value": "C", "link": "https://example.org/prueba"})
        self.client.post(close)
        evaluation.refresh_from_db()
        self.assertIsNotNone(evaluation.closed_at)
        first = evaluation.responses.first()
        self.assertEqual(self.client.post(reverse("response_edit", args=[first.pk]), {"quick": "P"}).status_code, 403)
        item = first.item
        item.delete()
        first.refresh_from_db()
        self.assertIsNone(first.item)
        self.assertTrue(first.statement)
        second = start_evaluation(self.standard, self.org, self.evaluator)
        self.assertEqual(second.responses.count(), evaluation.responses.count() - 1)

    def test_administration_only_for_staff(self):
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("admin:index")), "Gestión de contenido y usuarios")
