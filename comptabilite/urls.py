from django.urls import path

from . import views

app_name = "comptabilite"
urlpatterns = [
    path("missions/<int:mission_pk>/imports/", views.import_ajouter, name="import_ajouter"),
    path("imports/<int:pk>/colonnes/", views.correspondance, name="correspondance"),
    path("missions/<int:mission_pk>/balance/", views.balance, name="balance"),
    path("missions/<int:mission_pk>/liasse/<str:poste>/", views.liasse_poste, name="liasse_poste"),
]
