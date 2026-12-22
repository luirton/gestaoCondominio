import logging
import time
from datetime import datetime, timezone

from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger("core.health")


class HealthCheckView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = []

    @extend_schema(
        summary="Health check da API e do banco de dados",
        responses={
            200: inline_serializer(
                name="HealthCheckOkResponse",
                fields={
                    "status": serializers.CharField(),
                    "database": serializers.CharField(),
                    "latency_ms": serializers.FloatField(),
                    "timestamp": serializers.DateTimeField(),
                },
            ),
            503: inline_serializer(
                name="HealthCheckDegradedResponse",
                fields={
                    "status": serializers.CharField(),
                    "database": serializers.CharField(),
                    "timestamp": serializers.DateTimeField(),
                },
            ),
        },
    )
    def get(self, request):
        timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        try:
            started_at = time.perf_counter()
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            latency_ms = round((time.perf_counter() - started_at) * 1000, 2)
            response = Response(
                {
                    "status": "ok",
                    "database": "ok",
                    "latency_ms": latency_ms,
                    "timestamp": timestamp,
                },
                status=status.HTTP_200_OK,
            )
        except Exception:
            logger.exception("Health check failed: database unavailable")
            response = Response(
                {
                    "status": "degraded",
                    "database": "unavailable",
                    "timestamp": timestamp,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        response["Cache-Control"] = "no-store"
        return response
