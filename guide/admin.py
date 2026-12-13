import json
import tempfile
from io import StringIO
from pathlib import Path

from django.contrib import admin, messages
from django.core.management import call_command
from django.core.management.base import CommandError
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path, reverse
from django.utils.html import format_html

from .forms import CatalogImportForm, FamilyAdminForm, StandardAdminForm
from .management.commands.inicializar import Command as CatalogCommand
from .models import Family, Item, Organization, Section, Standard


admin.site.site_header = "ISO-Guía · Administración"
admin.site.site_title = "ISO-Guía"
admin.site.index_title = "Gestión de contenido y usuarios"


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    form = FamilyAdminForm
    search_fields = ["name"]
    change_list_template = "admin/guide/family/change_list.html"
    change_form_template = "admin/guide/family/change_form.html"

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "document_types" and field:
            field.help_text = format_html(
                '¿Tienes el catálogo completo? <a href="{}">Importar catálogo ISO</a>',
                reverse("admin:guide_family_import_catalog"),
            )
        return field

    def get_urls(self):
        custom = [path("importar-catalogo/", self.admin_site.admin_view(self.import_catalog),
                       name="guide_family_import_catalog")]
        return custom + super().get_urls()

    def import_catalog(self, request):
        if not (request.user.has_perm("guide.add_family") or request.user.has_perm("guide.change_family")):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        form = CatalogImportForm(request.POST or None, request.FILES or None)
        if request.method == "POST" and form.is_valid():
            upload = form.cleaned_data["catalog"]
            try:
                dataset = json.loads(upload.read().decode("utf-8-sig"))
                CatalogCommand().validate_dataset(dataset)
                with tempfile.TemporaryDirectory(prefix="iso-guia-catalogo-") as temporary:
                    catalog_path = Path(temporary) / "catalogo.json"
                    catalog_path.write_text(json.dumps(dataset, ensure_ascii=False), encoding="utf-8")
                    output = StringIO()
                    call_command("inicializar", catalog=str(catalog_path), sync=form.cleaned_data["sync"],
                                 stdout=output)
                self.message_user(request, output.getvalue().strip(), level=messages.SUCCESS)
                return HttpResponseRedirect(reverse("admin:guide_family_changelist"))
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError, CommandError) as exc:
                form.add_error("catalog", f"No se pudo importar el catálogo: {exc}")
        context = {
            **self.admin_site.each_context(request),
            "title": "Importar familia ISO",
            "opts": self.model._meta,
            "form": form,
            "media": form.media,
        }
        return render(request, "admin/guide/family/import_catalog.html", context)


class SectionInline(admin.StackedInline):
    model = Section
    extra = 1
    show_change_link = True


@admin.register(Standard)
class StandardAdmin(admin.ModelAdmin):
    form = StandardAdminForm
    inlines = [SectionInline]
    list_display = ["code", "title", "edition", "family", "kind", "active"]
    list_filter = ["kind", "family", "active", "access"]
    search_fields = ["code", "title"]
    prepopulated_fields = {"slug": ("code", "title")}
    autocomplete_fields = ["family", "related"]


class ItemInline(admin.TabularInline):
    model = Item
    extra = 1


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    inlines = [ItemInline]
    list_display = ["code", "title", "process", "standard", "order"]
    list_filter = ["standard__family", "standard"]
    search_fields = ["code", "title", "process", "standard__code"]
    autocomplete_fields = ["standard"]


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["code", "section", "role", "order"]
    list_filter = ["section__standard"]
    search_fields = ["code", "statement", "section__code", "section__standard__code"]
    autocomplete_fields = ["section"]


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ["name", "team_size", "profile"]
    search_fields = ["name", "profile"]
