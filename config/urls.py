from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path

from guide import views


urlpatterns = [
    path("", views.library, name="library"),
    path("mapa/", views.family_map, name="family_map"),
    path("normas/<slug:slug>/", views.standard_detail, name="standard"),
    path("tablero/", views.dashboard, name="dashboard"),
    path("organizaciones/nueva/", views.organization_create, name="organization_create"),
    path("normas/<slug:slug>/evaluar/", views.evaluation_start, name="evaluation_start"),
    path("evaluaciones/<int:pk>/", views.evaluation_detail, name="evaluation"),
    path("evaluaciones/<int:pk>/cerrar/", views.evaluation_close, name="evaluation_close"),
    path("evaluaciones/<int:pk>/reporte.xlsx", views.evaluation_export, name="evaluation_export"),
    path("respuestas/<int:pk>/", views.response_edit, name="response_edit"),
    path("evidencias/<int:pk>/descargar/", views.evidence_download, name="evidence_download"),
    path("evidencias/<int:pk>/eliminar/", views.evidence_delete, name="evidence_delete"),
    path("entrar/", auth.LoginView.as_view(), name="login"),
    path("salir/", auth.LogoutView.as_view(), name="logout"),
    path("administracion/", admin.site.urls),
]
