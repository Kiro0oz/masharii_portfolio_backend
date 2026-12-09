"""URL routes for Site Settings, Home, About, and Work endpoints under /api/v1/."""

from django.urls import path

from .views import (
    AboutContentAPIView,
    HomeContentAPIView,
    SiteConfigAPIView,
    WorkContentAPIView,
)

urlpatterns = [
    path("site/", SiteConfigAPIView.as_view(), name="site-config"),
    path("home/", HomeContentAPIView.as_view(), name="home-content"),
    path("about/", AboutContentAPIView.as_view(), name="about-content"),
    path("work/", WorkContentAPIView.as_view(), name="work-content"),
]
