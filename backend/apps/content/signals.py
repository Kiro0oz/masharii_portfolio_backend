"""Signals for creating default editor permissions group after migrations."""

from django.db.models.signals import post_migrate
from django.dispatch import receiver


def ensure_editors_group(**kwargs):
    """Create or update the limited 'Editors' group for content assistants."""
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType

    from apps.contact.models import ContactMessage
    from apps.content.models import Article, Book, Episode, Podcast, SharePreview
    from apps.site_content.models import (
        AboutPageSettings,
        CorporateSection,
        EducationPhoto,
        EntityLogo,
        ExperiencePillar,
        GlasgowReel,
        HomeSettings,
        MediaEventPhoto,
        MediaProductionCard,
        MemoryFrame,
        ProjectGalleryItem,
        ProjectUnit,
        SiteSettings,
        SocialLink,
        Stat,
        StoryPart,
        StoryPartImage,
        Testimonial,
        WorkPageSettings,
    )

    group, _ = Group.objects.get_or_create(name="Editors")

    perms = []
    for model in (
        Podcast,
        Episode,
        Article,
        Book,
        SharePreview,
        SiteSettings,
        SocialLink,
        HomeSettings,
        Stat,
        Testimonial,
        GlasgowReel,
        MemoryFrame,
        EntityLogo,
        AboutPageSettings,
        EducationPhoto,
        StoryPart,
        StoryPartImage,
        WorkPageSettings,
        ExperiencePillar,
        CorporateSection,
        ProjectUnit,
        ProjectGalleryItem,
        MediaProductionCard,
        MediaEventPhoto,
    ):
        ct = ContentType.objects.get_for_model(model)
        perms.extend(
            Permission.objects.filter(
                content_type=ct,
                codename__in=[
                    f"add_{model._meta.model_name}",
                    f"change_{model._meta.model_name}",
                    f"delete_{model._meta.model_name}",
                    f"view_{model._meta.model_name}",
                ],
            )
        )

    contact_ct = ContentType.objects.get_for_model(ContactMessage)
    perms.extend(
        Permission.objects.filter(
            content_type=contact_ct,
            codename__in=[
                "view_contactmessage",
                "change_contactmessage",
                "delete_contactmessage",
            ],
        )
    )

    if perms:
        group.permissions.set(perms)


@receiver(post_migrate)
def create_editors_group_on_migrate(sender, **kwargs):
    if sender.name in ("apps.content", "apps.site_content", "apps.contact"):
        ensure_editors_group()
