from django.urls import path

from . import views

app_name = "controles"
urlpatterns = [
    path("missions/<int:mission_pk>/relancer/", views.relancer, name="relancer"),
    path("anomalies/<int:pk>/", views.anomalie, name="anomalie"),
]
