"""Contact serializer with honeypot, HTML stripping, and length checks."""

import html
import re

import nh3
from rest_framework import serializers

from .models import ContactMessage

PHONE_ALLOWED_RE = re.compile(r"^\+?[\d\s\-()]+$")


def strip_plain_text(value: str) -> str:
    cleaned = nh3.clean(value or "", tags=set())
    return html.unescape(cleaned).strip()


class ContactSubmissionSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    phone = serializers.CharField(max_length=40)
    subject = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    message = serializers.CharField(max_length=3000)
    website = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_website(self, value: str) -> str:
        if value and value.strip():
            raise serializers.ValidationError("Invalid submission.")
        return ""

    def validate_name(self, value: str) -> str:
        cleaned = strip_plain_text(value)
        if len(cleaned) < 2 or len(cleaned) > 80:
            raise serializers.ValidationError("Name must be between 2 and 80 characters.")
        return cleaned

    def validate_phone(self, value: str) -> str:
        cleaned = strip_plain_text(value)
        if not PHONE_ALLOWED_RE.match(cleaned):
            raise serializers.ValidationError("Enter a valid phone number (6 to 20 digits, optional +).")
        digits = "".join(ch for ch in cleaned if ch.isdigit())
        if len(digits) < 6 or len(digits) > 20:
            raise serializers.ValidationError("Phone number must contain between 6 and 20 digits.")
        return cleaned[:20]

    def validate_subject(self, value: str) -> str:
        return strip_plain_text(value)[:150]

    def validate_message(self, value: str) -> str:
        cleaned = strip_plain_text(value)
        if len(cleaned) < 5 or len(cleaned) > 2000:
            raise serializers.ValidationError("Message must be between 5 and 2000 characters.")
        return cleaned

    def create(self, validated_data):
        validated_data.pop("website", None)
        return ContactMessage.objects.create(**validated_data)
