from django.urls import path

from . import views

app_name = "audit"
urlpatterns = [
    path("missions/<int:mission_pk>/seuil/", views.seuil, name="seuil"),
    path("missions/<int:mission_pk>/revue-analytique/", views.revue, name="revue"),
    path("missions/<int:mission_pk>/feuilles/<str:section>/", views.feuille, name="feuille"),
    path("missions/<int:mission_pk>/ajustements/", views.ajustements, name="ajustements"),
    path("missions/<int:mission_pk>/ajustements/<int:pk>/", views.ajustement_statut, name="ajustement_statut"),
]
