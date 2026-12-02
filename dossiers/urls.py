from django.urls import path

from . import views

app_name = "dossiers"
urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("cabinet/", views.cabinet, name="cabinet"),
    path("entites/nouvelle/", views.entite_creer, name="entite_creer"),
    path("entites/<int:pk>/", views.entite, name="entite"),
    path("entites/<int:pk>/modifier/", views.entite_modifier, name="entite_modifier"),
    path("entites/<int:entite_pk>/missions/nouvelle/", views.mission_creer, name="mission_creer"),
    path("entites/<int:entite_pk>/pieces/", views.piece_ajouter, name="piece_permanente"),
    path("entites/<int:entite_pk>/missions/<int:mission_pk>/pieces/", views.piece_ajouter, name="piece_mission"),
    path("missions/<int:pk>/", views.mission, name="mission"),
    path("missions/<int:pk>/modifier/", views.mission_modifier, name="mission_modifier"),
]
