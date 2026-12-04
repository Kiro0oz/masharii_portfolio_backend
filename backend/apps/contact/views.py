"""Public contact submission endpoint (dashboard storage only, no email)."""

import logging

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import ContactSubmissionSerializer
from .throttles import ContactSubmissionThrottle

logger = logging.getLogger(__name__)


class ContactOkResponseSerializer(serializers.Serializer):
    ok = serializers.BooleanField()


class ContactView(APIView):
    """Accept contact form submissions and store them for the admin dashboard."""

    authentication_classes = []
    permission_classes = []
    throttle_classes = [ContactSubmissionThrottle]

    @extend_schema(
        request=ContactSubmissionSerializer,
        responses={
            201: ContactOkResponseSerializer,
            400: OpenApiResponse(description="Validation errors"),
            429: OpenApiResponse(description="Rate limit exceeded (5 per hour)"),
        },
    )
    def post(self, request):
        serializer = ContactSubmissionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        # Log event without any personal data from the message
        logger.info("Contact submission stored.")
        return Response({"ok": True}, status=status.HTTP_201_CREATED)
