"""URL routes for contact submission endpoint."""

from django.urls import path

from .views import ContactView

urlpatterns = [
    path("contact/", ContactView.as_view(), name="contact-submit"),
]
