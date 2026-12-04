"""Tests for contact submission API, honeypot, throttling, and admin inbox workflow."""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.contact.models import ContactMessage


class ContactAPITests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_contact_submission_success_and_html_stripped(self):
        res = self.client.post(
            "/api/v1/contact/",
            {
                "name": "<b>Meshari Visitor</b>",
                "phone": "+966 53 395 6631",
                "subject": "<i>Media Inquiry</i>",
                "message": "<script>alert(1)</script>Hello, I would like to discuss a project.",
                "website": "",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data, {"ok": True})
        msg = ContactMessage.objects.get()
        self.assertEqual(msg.name, "Meshari Visitor")
        self.assertNotIn("<script", msg.message)
        self.assertEqual(msg.status, ContactMessage.Status.NEW)

    def test_contact_validation_errors(self):
        res = self.client.post(
            "/api/v1/contact/",
            {
                "name": "A",
                "phone": "123",
                "message": "Hi",
                "website": "",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("errors", res.data)
        self.assertIn("name", res.data["errors"])
        self.assertIn("phone", res.data["errors"])
        self.assertIn("message", res.data["errors"])

    def test_contact_honeypot_blocks_bots(self):
        res = self.client.post(
            "/api/v1/contact/",
            {
                "name": "Bot User",
                "phone": "+966500000000",
                "message": "Spam message content here.",
                "website": "https://spam.example.com",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("errors", res.data)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_contact_throttling_five_per_hour(self):
        payload = {
            "name": "Valid User",
            "phone": "+966500000001",
            "message": "Valid inquiry message text.",
            "website": "",
        }
        for i in range(5):
            res = self.client.post("/api/v1/contact/", payload, format="json")
            self.assertEqual(res.status_code, 201, f"Request {i+1} unexpectedly failed: {res.data}")

        sixth = self.client.post("/api/v1/contact/", payload, format="json")
        self.assertEqual(sixth.status_code, 429)


class ContactAdminWorkflowTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser("admin2", "admin2@example.com", "StrongPass!123")
        self.msg = ContactMessage.objects.create(
            name="Sami",
            phone="+966551234567",
            subject="Podcast",
            message="Interested in collaboration.",
        )

    def test_opening_new_message_marks_it_read(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.msg.status, ContactMessage.Status.NEW)

        resp = self.client.get(f"/manage/contact/contactmessage/{self.msg.pk}/change/")
        self.assertEqual(resp.status_code, 200)
        self.msg.refresh_from_db()
        self.assertEqual(self.msg.status, ContactMessage.Status.READ)
