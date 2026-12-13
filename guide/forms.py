from django import forms
from django.utils.text import slugify
from decimal import Decimal, InvalidOperation
import re

from .models import Family, Organization, Response, Standard, validate_web_url


FILE_LIMIT = 5 * 1024 * 1024
CATALOG_LIMIT = 2 * 1024 * 1024


class CatalogImportForm(forms.Form):
    catalog = forms.FileField(label="Catálogo JSON", help_text="Archivo JSON de una familia (máximo 2 MiB).")
    sync = forms.BooleanField(label="Actualizar registros existentes", required=False,
                              help_text="Agrega y actualiza contenido coincidente sin borrar registros.")

    def clean_catalog(self):
        upload = self.cleaned_data["catalog"]
        if upload.size > CATALOG_LIMIT:
            raise forms.ValidationError("El catálogo supera los 2 MiB.")
        if not upload.name.lower().endswith(".json"):
            raise forms.ValidationError("Selecciona un archivo con extensión .json.")
        return upload


class FamilyAdminForm(forms.ModelForm):
    document_types_text = forms.CharField(
        label="Categorías de documentos", required=False,
        help_text="Una por línea con formato clave | Nombre. Ejemplo: gestion | Gestión.",
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    class Meta:
        model = Family
        fields = ["name", "description"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["document_types_text"].initial = "\n".join(
            f"{entry['key']} | {entry['label']}" for entry in (self.instance.document_types or [])
        )

    def clean_document_types_text(self):
        lines = [line.strip() for line in self.cleaned_data["document_types_text"].splitlines() if line.strip()]
        result, seen = [], set()
        for line in lines:
            if "|" in line:
                key, label = (part.strip() for part in line.split("|", 1))
            else:
                label = line
                key = slugify(label).replace("-", "_")
            if not key or len(key) > 40 or not label:
                raise forms.ValidationError("Usa el formato clave | Nombre y limita la clave a 40 caracteres.")
            if key in seen or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for char in key):
                raise forms.ValidationError(f"La clave «{key}» está repetida o contiene caracteres no permitidos.")
            seen.add(key)
            result.append({"key": key, "label": label})
        if not result:
            raise forms.ValidationError("Añade al menos una categoría para agrupar las normas.")
        self.cleaned_data["document_types"] = result
        return self.cleaned_data["document_types_text"]

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.document_types = self.cleaned_data["document_types"]
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class StandardAdminForm(forms.ModelForm):
    kind = forms.ChoiceField(label="Tipo de documento", choices=(),
                             help_text="Se elige entre las categorías definidas en la familia.")
    response_scale = forms.CharField(
        label="Opciones de respuesta", required=False, widget=forms.Textarea(attrs={"rows": 5}),
        help_text="Opcional; una por línea: código | rótulo | peso | excluida (sí/no). Ej.: OK | Implementado | 1 | no",
    )
    score_thresholds = forms.CharField(
        label="Umbrales de estado", required=False, widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Opcional; una por línea: porcentaje mínimo | estado. Ej.: 80 | Avanzado",
    )
    unstarted_label = forms.CharField(label="Estado sin respuestas", required=False, max_length=80)
    excluded_label = forms.CharField(label="Estado si todo se excluye", required=False, max_length=80)

    class Meta:
        model = Standard
        exclude = ["scoring_scheme"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        family_id = self.data.get("family") or self.initial.get("family") or self.instance.family_id
        families = Family.objects.filter(pk=family_id) if family_id else Family.objects.all()
        choices, seen = [("", "Selecciona una categoría")], set()
        for family in families:
            for entry in family.document_types or []:
                key = entry["key"]
                if key not in seen:
                    label = entry["label"] if family_id else f"{family.name} · {entry['label']} ({key})"
                    choices.append((key, label))
                    seen.add(key)
        self.fields["kind"].choices = choices
        scheme = self.instance.scoring_scheme or {}
        self.fields["response_scale"].initial = "\n".join(
            f"{entry['code']} | {entry['label']} | {entry.get('weight', 0)} | {'sí' if entry.get('excluded') else 'no'}"
            for entry in scheme.get("responses", [])
        )
        self.fields["score_thresholds"].initial = "\n".join(
            f"{entry['minimum']} | {entry['label']}" for entry in scheme.get("thresholds", [])
        )
        self.fields["unstarted_label"].initial = scheme.get("unstarted_label", "No iniciado")
        self.fields["excluded_label"].initial = scheme.get("excluded_label", "No aplica")

    def clean(self):
        data = super().clean()
        response_lines = [line.strip() for line in data.get("response_scale", "").splitlines() if line.strip()]
        threshold_lines = [line.strip() for line in data.get("score_thresholds", "").splitlines() if line.strip()]
        if not response_lines and not threshold_lines:
            data["built_scoring_scheme"] = {}
            return data
        responses, codes = [], set()
        for line in response_lines:
            parts = [part.strip() for part in line.split("|")]
            if len(parts) != 4:
                self.add_error("response_scale", "Cada opción debe tener cuatro partes separadas por |.")
                continue
            code, label, weight_text, excluded_text = parts
            try:
                weight = Decimal(weight_text)
            except InvalidOperation:
                self.add_error("response_scale", f"Peso inválido en «{code}».")
                continue
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,2}", code) or not label or code in codes or weight < 0:
                self.add_error("response_scale", f"Revisa código, rótulo, peso o duplicados en «{code}».")
                continue
            excluded_value = excluded_text.casefold() in {"sí", "si", "yes", "true", "1"}
            if excluded_text.casefold() not in {"sí", "si", "yes", "true", "1", "no", "false", "0"}:
                self.add_error("response_scale", f"Indica sí o no para exclusión en «{code}».")
                continue
            codes.add(code)
            responses.append({"code": code, "label": label, "weight": float(weight), "excluded": excluded_value})
        if len(responses) < 2 or not any(row["weight"] > 0 and not row["excluded"] for row in responses):
            self.add_error("response_scale", "Define al menos dos opciones y una puntuable con peso mayor que cero.")
        thresholds = []
        for line in threshold_lines:
            parts = [part.strip() for part in line.split("|", 1)]
            try:
                minimum = Decimal(parts[0])
            except (InvalidOperation, IndexError):
                self.add_error("score_thresholds", f"Umbral inválido: {line}")
                continue
            if len(parts) != 2 or not parts[1] or not Decimal(0) <= minimum <= Decimal(100):
                self.add_error("score_thresholds", f"Usa porcentaje entre 0 y 100 y un estado: {line}")
                continue
            thresholds.append({"minimum": float(minimum), "label": parts[1]})
        if not thresholds:
            self.add_error("score_thresholds", "Define al menos un umbral de estado.")
        if not self.errors:
            data["built_scoring_scheme"] = {
                "responses": responses, "thresholds": thresholds,
                "unstarted_label": data.get("unstarted_label") or "No iniciado",
                "excluded_label": data.get("excluded_label") or "No aplica",
            }
        return data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.scoring_scheme = self.cleaned_data.get("built_scoring_scheme", instance.scoring_scheme or {})
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class OrganizationForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ["name", "team_size", "profile"]
        widgets = {"profile": forms.TextInput(attrs={"list": "profiles"})}


class ResponseForm(forms.ModelForm):
    link = forms.URLField(label="Enlace de evidencia", required=False, max_length=500,
                          assume_scheme="https", validators=[validate_web_url])
    file = forms.FileField(label="Archivo de evidencia", required=False, help_text="Máximo 5 MiB.")
    description = forms.CharField(label="Descripción de la evidencia", required=False, max_length=160)

    class Meta:
        model = Response
        fields = ["value", "responsible", "date", "observation", "improvement"]
        widgets = {
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "observation": forms.Textarea(attrs={"rows": 3, "maxlength": 3000}),
            "improvement": forms.Textarea(attrs={"rows": 3, "maxlength": 3000}),
        }

    def __init__(self, *args, **kwargs):
        scheme = kwargs.pop("scoring_scheme", None)
        super().__init__(*args, **kwargs)
        if scheme is not None:
            from .services import response_choices
            self.fields["value"].choices = [("", "Sin evaluar"), *response_choices(scheme)]

    def clean_file(self):
        file = self.cleaned_data.get("file")
        if file and file.size > FILE_LIMIT:
            raise forms.ValidationError("El archivo supera los 5 MiB.")
        return file

    def clean(self):
        data = super().clean()
        for field in ("observation", "improvement"):
            if len(data.get(field, "")) > 3000:
                self.add_error(field, "Usa hasta 3000 caracteres.")
        if data.get("file") and data.get("link"):
            self.add_error("file", "Adjunta un archivo o un enlace en cada guardado.")
        if data.get("description") and not (data.get("file") or data.get("link")):
            self.add_error("description", "Selecciona un archivo o indica el enlace de esta evidencia.")
        return data
