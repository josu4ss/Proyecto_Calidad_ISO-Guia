from django.contrib import admin

from .models import Family, Item, Organization, Section, Standard


admin.site.site_header = "ISO-Guía 29110 · Administración"
admin.site.site_title = "ISO-Guía 29110"
admin.site.index_title = "Gestión de contenido y usuarios"


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(Standard)
class StandardAdmin(admin.ModelAdmin):
    list_display = ["code", "title", "edition", "family", "kind", "active"]
    list_filter = ["kind", "family", "active", "access"]
    search_fields = ["code", "title"]
    prepopulated_fields = {"slug": ("code", "title")}
    autocomplete_fields = ["family", "related"]


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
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
