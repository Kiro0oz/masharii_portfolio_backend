"""Template tags supplying dashboard summary cards and unread inbox count."""

from django import template

from apps.contact.models import ContactMessage
from apps.content.models import Article, Book, Episode, Podcast

register = template.Library()


@register.simple_tag
def get_dashboard_summary():
    """Return counts and latest messages for the custom admin index page."""
    return {
        "published_podcasts": Podcast.objects.filter(is_published=True).count(),
        "total_podcasts": Podcast.objects.count(),
        "total_episodes": Episode.objects.filter(is_published=True).count(),
        "published_articles": Article.objects.filter(is_published=True).count(),
        "total_articles": Article.objects.count(),
        "published_books": Book.objects.filter(is_published=True).count(),
        "total_books": Book.objects.count(),
        "unread_messages": ContactMessage.objects.filter(
            status=ContactMessage.Status.NEW
        ).count(),
        "latest_messages": list(ContactMessage.objects.all()[:5]),
    }


@register.simple_tag
def get_unread_contact_count() -> int:
    """Return unread contact message count for the sidebar/header badge."""
    return ContactMessage.objects.filter(status=ContactMessage.Status.NEW).count()
