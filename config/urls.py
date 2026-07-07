from django.urls import path

from scoring.api import api


urlpatterns = [
    path("api/", api.urls),
]
