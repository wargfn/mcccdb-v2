"""Root django-ninja OpenAPI v1 router for MCCCDB v2."""

from __future__ import annotations

from django.db import connection
from ninja import NinjaAPI, Schema

from apps.accounts.api import router as accounts_router
from apps.cards.api import router as cards_router
from apps.cards.models import Card, Pack

api = NinjaAPI(
    title="MCCCDB v2 API",
    version="1.0.0",
    description="Modern REST/OpenAPI backend for Marvel Champions Custom Content Deck Builder.",
    docs_url="/docs",
)


class HealthOut(Schema):
    status: str
    database: str
    packs_count: int
    cards_count: int


@api.get("/health", response=HealthOut, tags=["System"])
def health_check(request):
    """Health check with basic catalog counts."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return HealthOut(
        status="ok",
        database=connection.vendor,
        packs_count=Pack.objects.count(),
        cards_count=Card.objects.count(),
    )


api.add_router("/auth", accounts_router, tags=["Auth"])
api.add_router("", cards_router)
