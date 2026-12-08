from django import forms

from .models import Organization, Response, validate_web_url


FILE_LIMIT = 5 * 1024 * 1024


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
