from django.urls import path

from . import views

app_name = "planification"
urlpatterns = [
    path("missions/<int:mission_pk>/seuil/", views.seuil, name="seuil"),
    path("missions/<int:mission_pk>/revue-analytique/", views.revue_analytique, name="revue_analytique"),
]
