from django.conf import settings
from django.core.validators import MinValueValidator, URLValidator
from django.db import models


validate_web_url = URLValidator(schemes=["https", "http"])


class Family(models.Model):
    name = models.CharField("nombre", max_length=120, unique=True)
    description = models.TextField("descripción")
    document_types = models.JSONField("tipos de documento", default=list, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "familia"

    def __str__(self):
        return self.name


class Standard(models.Model):
    class Access(models.TextChoices):
        FREE = "gratuito", "Gratuito"
        PAID = "pago", "De pago"
        INSTITUTION = "institucional", "Institucional"

    family = models.ForeignKey(Family, on_delete=models.PROTECT, related_name="standards")
    slug = models.SlugField("identificador URL", unique=True)
    code = models.CharField("código", max_length=45)
    title = models.CharField("título", max_length=180)
    edition = models.CharField("edición", max_length=45)
    edition_note = models.TextField("notas de edición", blank=True)
    checklist_basis = models.CharField("base de la lista", max_length=140, blank=True)
    scoring_scheme = models.JSONField("esquema de evaluación", default=dict, blank=True)
    kind = models.CharField("tipo", max_length=40)
    purpose = models.CharField("propósito", max_length=260)
    introduction = models.TextField("introducción")
    audience = models.CharField("audiencia", max_length=230)
    profiles = models.CharField("perfiles", max_length=230)
    contents = models.TextField("contenido principal", help_text="Una entrada por línea.")
    official_url = models.URLField("enlace oficial", max_length=500, validators=[validate_web_url])
    access = models.CharField("acceso", max_length=16, choices=Access)
    extra_url = models.URLField("fuente adicional", max_length=500, blank=True, validators=[validate_web_url])
    extra_label = models.CharField("rótulo de fuente adicional", max_length=120, blank=True)
    related = models.ManyToManyField("self", symmetrical=False, blank=True, verbose_name="normas vinculadas")
    active = models.BooleanField("visible en el catálogo", default=True)
    order = models.PositiveIntegerField("orden", default=0)

    class Meta:
        ordering = ["order", "code"]
        verbose_name = "norma"
        constraints = [models.UniqueConstraint(fields=["family", "code", "edition"], name="unique_standard_code_edition")]

    def __str__(self):
        return f"{self.code} · {self.title}"


class Section(models.Model):
    standard = models.ForeignKey(Standard, on_delete=models.CASCADE, related_name="sections", verbose_name="norma")
    process = models.CharField("proceso", max_length=100)
    code = models.CharField("código", max_length=25)
    title = models.CharField("actividad o apartado", max_length=130)
    order = models.PositiveIntegerField("orden", default=0)

    class Meta:
        ordering = ["order", "code"]
        verbose_name = "apartado"
        constraints = [models.UniqueConstraint(fields=["standard", "code"], name="unique_section_code")]

    def __str__(self):
        return f"{self.standard.code} · {self.code} · {self.title}"


class Item(models.Model):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="items", verbose_name="apartado")
    code = models.CharField("código", max_length=25)
    statement = models.TextField("enunciado")
    expected = models.CharField("evidencia esperada", max_length=220)
    role = models.CharField("rol responsable", max_length=130)
    order = models.PositiveIntegerField("orden", default=0)

    class Meta:
        ordering = ["order", "code"]
        verbose_name = "ítem"
        constraints = [models.UniqueConstraint(fields=["section", "code"], name="unique_item_code")]

    def __str__(self):
        return f"{self.section.standard.code} · {self.code}"


class Organization(models.Model):
    name = models.CharField("nombre", max_length=130, unique=True)
    team_size = models.PositiveSmallIntegerField("tamaño del equipo", validators=[MinValueValidator(1)])
    profile = models.CharField("perfil objetivo", max_length=100)

    class Meta:
        ordering = ["name"]
        verbose_name = "organización"
        verbose_name_plural = "organizaciones"

    def __str__(self):
        return self.name


class Evaluation(models.Model):
    standard = models.ForeignKey(Standard, on_delete=models.PROTECT, verbose_name="norma")
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, verbose_name="organización")
    evaluator = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    evaluator_name = models.CharField(max_length=160)
    standard_code = models.CharField(max_length=45)
    standard_title = models.CharField(max_length=180)
    standard_edition = models.CharField(max_length=45)
    checklist_basis = models.CharField(max_length=140, blank=True)
    scoring_scheme = models.JSONField(default=dict, blank=True)
    organization_name = models.CharField(max_length=130)
    organization_profile = models.CharField(max_length=100)
    organization_team_size = models.PositiveSmallIntegerField()
    started_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at", "-pk"]
        verbose_name = "evaluación"
        verbose_name_plural = "evaluaciones"
        constraints = [models.UniqueConstraint(
            fields=["standard", "organization"], condition=models.Q(closed_at__isnull=True),
            name="one_draft_per_org_standard",
        )]


class Response(models.Model):
    class Value(models.TextChoices):
        COMPLIES = "C", "Cumple"
        PARTIAL = "P", "Cumple parcialmente"
        FAILS = "NC", "No cumple"
        EXCLUDED = "NA", "No aplica"

    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name="responses")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.SET_NULL)
    process = models.CharField(max_length=100)
    section_code = models.CharField(max_length=25)
    section_title = models.CharField(max_length=130)
    code = models.CharField(max_length=25)
    statement = models.TextField()
    expected = models.CharField(max_length=220)
    role = models.CharField(max_length=130)
    order = models.PositiveIntegerField()
    value = models.CharField("resultado", max_length=2, choices=Value, blank=True)
    observation = models.TextField("observaciones", blank=True)
    improvement = models.TextField("acción de mejora", blank=True)
    responsible = models.CharField("responsable", max_length=130, blank=True)
    date = models.DateField("fecha", null=True, blank=True)

    class Meta:
        ordering = ["order", "pk"]
        constraints = [models.UniqueConstraint(fields=["evaluation", "order"], name="unique_snapshot_order")]


class Evidence(models.Model):
    class Kind(models.TextChoices):
        LINK = "link", "Enlace"
        FILE = "file", "Archivo"

    response = models.ForeignKey(Response, on_delete=models.CASCADE, related_name="evidence")
    kind = models.CharField(max_length=4, choices=Kind)
    url = models.URLField(max_length=500, blank=True, validators=[validate_web_url])
    filename = models.CharField(max_length=255, blank=True)
    payload = models.BinaryField(null=True, blank=True)
    description = models.CharField(max_length=160, blank=True)
