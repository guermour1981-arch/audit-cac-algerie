from django.urls import path

from . import views

app_name = "rapports"
urlpatterns = [
    path("missions/<int:mission_pk>/<str:type_>/", views.rapport, name="rapport"),
    path("missions/<int:mission_pk>/<str:type_>/textes/", views.textes, name="textes"),
    path("missions/<int:mission_pk>/<str:type_>/export/<str:format_>/", views.exporter, name="exporter"),
    path("missions/<int:mission_pk>/general/questions/", views.question_ajouter, name="question_ajouter"),
    path("missions/<int:mission_pk>/general/paragraphes/", views.paragraphe_ajouter, name="paragraphe_ajouter"),
    path("missions/<int:mission_pk>/special/conventions/", views.convention_ajouter, name="convention_ajouter"),
    path("missions/<int:mission_pk>/supprimer/<str:quoi>/<int:pk>/", views.supprimer, name="supprimer"),
]
