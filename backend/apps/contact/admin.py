"""Admin configuration for ContactMessage inbox."""

import csv
from urllib.parse import quote

from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html

from .models import ContactMessage


@admin.action(description="Mark selected messages as Read")
def mark_as_read(modeladmin, request, queryset):
    queryset.update(status=ContactMessage.Status.READ)


@admin.action(description="Mark selected messages as Unread (New)")
def mark_as_unread(modeladmin, request, queryset):
    queryset.update(status=ContactMessage.Status.NEW)


@admin.action(description="Archive selected messages")
def mark_as_archived(modeladmin, request, queryset):
    queryset.update(status=ContactMessage.Status.ARCHIVED)


@admin.action(description="Export selected messages to CSV")
def export_messages_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="contact-messages.csv"'
    response.write("\ufeff")  # UTF-8 BOM for Excel Arabic support
    writer = csv.writer(response)
    writer.writerow(["ID", "Name", "Phone", "Subject", "Message", "Status", "Internal Note", "Received At"])
    for msg in queryset:
        writer.writerow([
            msg.pk,
            msg.name,
            msg.phone,
            msg.subject,
            msg.message,
            msg.get_status_display(),
            msg.internal_note,
            msg.created_at.isoformat(),
        ])
    return response


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        "unread_badge",
        "name",
        "phone",
        "subject_preview",
        "status",
        "created_at",
        "quick_actions",
    )
    list_display_links = ("unread_badge", "name", "subject_preview")
    list_filter = ("status", "created_at")
    search_fields = ("name", "phone", "subject", "message", "internal_note")
    readonly_fields = ("name", "phone", "subject", "message", "created_at", "reply_buttons")
    actions = [mark_as_read, mark_as_unread, mark_as_archived, export_messages_csv]

    fieldsets = (
        (
            "Sender Details",
            {
                "fields": ("name", "phone", "subject", "message", "created_at", "reply_buttons"),
            },
        ),
        (
            "Workflow & Notes",
            {
                "fields": ("status", "internal_note"),
            },
        ),
    )

    def has_add_permission(self, request) -> bool:
        return False

    def change_view(self, request, object_id, form_url="", extra_context=None):
        if request.method == "GET":
            ContactMessage.objects.filter(
                pk=object_id, status=ContactMessage.Status.NEW
            ).update(status=ContactMessage.Status.READ)
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.display(description="Inbox")
    def unread_badge(self, obj: ContactMessage) -> str:
        if obj.status == ContactMessage.Status.NEW:
            return format_html(
                '<span class="inbox-pill inbox-pill-new">NEW</span>'
            )
        if obj.status == ContactMessage.Status.REPLIED:
            return format_html(
                '<span class="inbox-pill inbox-pill-replied">REPLIED</span>'
            )
        if obj.status == ContactMessage.Status.ARCHIVED:
            return format_html(
                '<span class="inbox-pill inbox-pill-archived">ARCHIVED</span>'
            )
        return format_html('<span class="inbox-pill inbox-pill-read">READ</span>')

    @admin.display(description="Subject / Message")
    def subject_preview(self, obj: ContactMessage) -> str:
        text = obj.subject or obj.message
        if len(text) > 60:
            return f"{text[:57]}..."
        return text

    @admin.display(description="Reply")
    def quick_actions(self, obj: ContactMessage) -> str:
        digits = obj.whatsapp_digits
        wa_link = f"https://wa.me/{digits}" if digits else ""
        mail_subject = quote(f"Re: {obj.subject or 'Your message'}")
        mail_link = f"mailto:?subject={mail_subject}"
        if wa_link:
            return format_html(
                '<a class="btn btn-xs btn-success mr-1" href="{}" target="_blank" rel="noopener">WhatsApp</a>'
                '<a class="btn btn-xs btn-outline-secondary" href="{}">Email</a>',
                wa_link,
                mail_link,
            )
        return format_html(
            '<a class="btn btn-xs btn-outline-secondary" href="{}">Email</a>',
            mail_link,
        )

    @admin.display(description="Quick reply")
    def reply_buttons(self, obj: ContactMessage) -> str:
        digits = obj.whatsapp_digits
        mail_subject = quote(f"Re: {obj.subject or 'Portfolio inquiry'}")
        mail_body = quote(f"Hello {obj.name},\n\nThank you for reaching out.\n")
        mail_link = f"mailto:?subject={mail_subject}&body={mail_body}"
        if digits:
            wa_text = quote(f"مرحباً {obj.name}، شكراً لتواصلك.")
            wa_link = f"https://wa.me/{digits}?text={wa_text}"
            return format_html(
                '<a class="btn btn-sm btn-success mr-2" href="{}" target="_blank" rel="noopener">'
                '<i class="fab fa-whatsapp mr-1"></i> Reply via WhatsApp</a>'
                '<a class="btn btn-sm btn-primary" href="{}">'
                '<i class="fas fa-envelope mr-1"></i> Reply via Email</a>',
                wa_link,
                mail_link,
            )
        return format_html(
            '<a class="btn btn-sm btn-primary" href="{}">'
            '<i class="fas fa-envelope mr-1"></i> Reply via Email</a>',
            mail_link,
        )
