"""Contact inbox models (dashboard-only messages, no outbound email)."""

from django.db import models


class ContactMessage(models.Model):
    """Visitor message submitted from the portfolio footer contact form."""

    class Status(models.TextChoices):
        NEW = "new", "New (Unread)"
        READ = "read", "Read"
        REPLIED = "replied", "Replied"
        ARCHIVED = "archived", "Archived"

    name = models.CharField("Sender name", max_length=80)
    phone = models.CharField("Mobile number", max_length=20)
    subject = models.CharField("Subject", max_length=150, blank=True)
    message = models.TextField("Message")
    status = models.CharField(
        "Status",
        max_length=16,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    internal_note = models.TextField(
        "Internal note",
        blank=True,
        help_text="Private notes visible only inside this dashboard.",
    )
    created_at = models.DateTimeField("Received at", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contact Message"
        verbose_name_plural = "Contact Messages"

    def __str__(self) -> str:
        return f"{self.name} ({self.phone})"

    @property
    def whatsapp_digits(self) -> str:
        return "".join(ch for ch in self.phone if ch.isdigit())
