"""Tests for the marvelsdb JSON importer, custom content namespacing, and /api/v1/* API."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from django.core.management import call_command
from django.test import Client

from apps.accounts.models import User
from apps.cards.importer import import_marvelsdb_directory
from apps.cards.models import Card, Pack, PackStatus


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


@pytest.fixture
def sample_official_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "marvelsdb-json-data"
    _write_json(
        repo / "factions.json",
        [
            {"code": "hero", "name": "Hero", "is_primary": True},
            {"code": "aggression", "name": "Aggression", "is_primary": True},
            {"code": "pool", "name": "'Pool", "is_primary": True},
            {"code": "basic", "name": "Basic", "is_primary": True},
            {"code": "encounter", "name": "Encounter", "is_primary": False},
        ],
    )
    _write_json(
        repo / "types.json",
        [
            {"code": "hero", "name": "Hero"},
            {"code": "alter_ego", "name": "Alter-Ego"},
            {"code": "event", "name": "Event"},
            {"code": "ally", "name": "Ally"},
            {"code": "villain", "name": "Villain"},
        ],
    )
    _write_json(repo / "subtypes.json", [{"code": "obligation", "name": "Obligation"}])
    _write_json(
        repo / "packtypes.json",
        [
            {"code": "core", "name": "Core Set"},
            {"code": "hero", "name": "Hero Pack"},
        ],
    )
    _write_json(
        repo / "settypes.json",
        [
            {"code": "hero", "name": "Hero"},
            {"code": "villain", "name": "Villain"},
        ],
    )
    _write_json(
        repo / "sets.json",
        [
            {"code": "spider_man", "name": "Spider-Man", "card_set_type_code": "hero"},
            {"code": "rhino", "name": "Rhino", "card_set_type_code": "villain"},
        ],
    )
    _write_json(
        repo / "packs.json",
        [
            {
                "code": "core",
                "name": "Core Set",
                "pack_type_code": "core",
                "position": 1,
                "size": 193,
                "wave": 1,
                "legacy": True,
                "date_release": "2019-11-01",
            },
            {
                "code": "deadpool",
                "name": "Deadpool",
                "pack_type_code": "hero",
                "position": 40,
                "size": 60,
                "wave": 7,
                "legacy": False,
                "date_release": "2023-11-17",
            },
        ],
    )
    _write_json(
        repo / "pack" / "core.json",
        [
            {
                "code": "01001a",
                "pack_code": "core",
                "faction_code": "hero",
                "type_code": "hero",
                "set_code": "spider_man",
                "position": 1,
                "quantity": 1,
                "name": "Spider-Man",
                "traits": "Avenger.",
                "thwart": 1,
                "attack": 2,
                "defense": 3,
                "hand_size": 5,
                "health": 10,
                "is_unique": True,
                "double_sided": True,
                "back_link": "01001b",
                "text": "<b>Interrupt</b>: When the villain initiates an attack against you, draw 1 card.",
            },
            {
                "code": "01001b",
                "pack_code": "core",
                "faction_code": "hero",
                "type_code": "alter_ego",
                "set_code": "spider_man",
                "position": 1,
                "quantity": 1,
                "name": "Peter Parker",
                "traits": "Genius.",
                "recover": 3,
                "hand_size": 6,
                "health": 10,
                "is_unique": True,
                "hidden": True,
                "text": "<b>Resource</b>: Generate a [mental] resource.",
            },
            {
                "code": "01053",
                "pack_code": "core",
                "faction_code": "aggression",
                "type_code": "event",
                "position": 53,
                "quantity": 3,
                "deck_limit": 3,
                "name": "Uppercut",
                "cost": 3,
                "resource_physical": 1,
                "traits": "Attack.",
                "text": "<b>Hero Action</b> <i>(attack)</i>: Deal 5 damage to an enemy.",
            },
        ],
    )
    _write_json(
        repo / "pack" / "core_encounter.json",
        [
            {
                "code": "01094",
                "pack_code": "core",
                "faction_code": "encounter",
                "type_code": "villain",
                "set_code": "rhino",
                "position": 94,
                "quantity": 1,
                "name": "Rhino",
                "stage": "I",
                "attack": 2,
                "scheme": 1,
                "health": 14,
                "health_per_hero": True,
                "traits": "Brute. Criminal.",
            }
        ],
    )
    _write_json(
        repo / "pack" / "deadpool.json",
        [
            {
                "code": "44020",
                "pack_code": "deadpool",
                "faction_code": "pool",
                "type_code": "event",
                "position": 20,
                "quantity": 3,
                "deck_limit": 3,
                "name": "Not My Responsibility",
                "cost": 0,
                "resource_wild": 1,
                "text": "Redirect damage.",
            },
            {
                "code": "44030",
                "pack_code": "deadpool",
                "position": 30,
                "quantity": 2,
                "duplicate_of": "01053",
            },
        ],
    )
    return repo


@pytest.fixture
def sample_custom_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "custom-daredevil"
    _write_json(
        repo / "sets.json",
        [{"code": "daredevil", "name": "Daredevil", "card_set_type_code": "hero"}],
    )
    _write_json(
        repo / "packs.json",
        [
            {
                "code": "daredevil",
                "name": "Daredevil Custom Hero",
                "pack_type_code": "hero",
                "position": 1,
                "size": 15,
                "version": "1.2.0",
                "description": "Community custom Daredevil hero pack.",
            }
        ],
    )
    _write_json(
        repo / "pack" / "daredevil.json",
        [
            {
                "code": "dd_001a",
                "pack_code": "daredevil",
                "faction_code": "hero",
                "type_code": "hero",
                "set_code": "daredevil",
                "position": 1,
                "quantity": 1,
                "name": "Daredevil",
                "traits": "Defender.",
                "thwart": 2,
                "attack": 2,
                "defense": 2,
                "health": 10,
                "is_unique": True,
                "back_link": "dd_001b",
                "deck_options": [{"faction": ["aggression", "justice"], "limit": 6}],
            },
            {
                "code": "dd_001b",
                "pack_code": "daredevil",
                "faction_code": "hero",
                "type_code": "alter_ego",
                "set_code": "daredevil",
                "position": 1,
                "quantity": 1,
                "name": "Matt Murdock",
                "traits": "Attorney.",
                "recover": 3,
                "health": 10,
                "is_unique": True,
                "hidden": True,
            },
        ],
    )
    return repo


@pytest.mark.django_db
def test_official_and_custom_import_idempotency(
    sample_official_repo: Path, sample_custom_repo: Path
):
    creator = User.objects.create_user(username="HitchDev", password="password123")

    # Official import
    report1 = import_marvelsdb_directory(sample_official_repo)
    assert report1.packs == 2
    assert report1.cards_created == 6
    assert report1.duplicates_linked == 1
    assert report1.back_links_resolved == 1
    assert report1.warnings == []

    # Verify back_link and duplicate_of inheritance
    spidey = Card.objects.get(code="01001a")
    assert spidey.linked_to is not None
    assert spidey.linked_to.code == "01001b"

    reprint = Card.objects.get(code="44030")
    assert reprint.duplicate_of_id == Card.objects.get(code="01053").id
    assert reprint.name == "Uppercut"
    assert reprint.cost == 3
    assert reprint.pack.code == "deadpool"

    # Re-importing official repo should be idempotent (0 new cards)
    report2 = import_marvelsdb_directory(sample_official_repo)
    assert report2.cards_created == 0
    assert report2.cards_updated == 6

    # Custom content import via CLI should namespace codes by creator
    call_command(
        "import_marvelsdb",
        str(sample_custom_repo),
        "--custom",
        "--creator",
        "HitchDev",
        "--status",
        PackStatus.DRAFT,
    )
    custom_pack = Pack.objects.get(code="cc_hitchdev_daredevil")
    assert custom_pack.is_official is False
    assert custom_pack.status == PackStatus.DRAFT
    assert custom_pack.creator == creator

    dd_hero = Card.objects.get(code="cc_hitchdev_dd_001a")
    assert dd_hero.is_official is False
    assert dd_hero.linked_to is not None
    assert dd_hero.linked_to.code == "cc_hitchdev_dd_001b"
    assert dd_hero.deck_options == [{"faction": ["aggression", "justice"], "limit": 6}]


@pytest.mark.django_db
def test_v1_catalog_pack_card_and_auth_endpoints(
    sample_official_repo: Path, sample_custom_repo: Path
):
    creator = User.objects.create_user(
        username="creator1", email="creator1@example.com", password="secret-password-123"
    )
    import_marvelsdb_directory(sample_official_repo)
    import_marvelsdb_directory(
        sample_custom_repo,
        is_official=False,
        creator=creator,
        custom_status=PackStatus.DRAFT,
    )

    client = Client()

    # Health endpoint
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["packs_count"] == 3
    assert body["cards_count"] == 8

    # Anonymous user should NOT see draft custom packs
    packs_anon = client.get("/api/v1/packs").json()
    assert {p["code"] for p in packs_anon} == {"core", "deadpool"}

    # Legacy filter works
    current_packs = client.get("/api/v1/packs?legacy=false").json()
    assert [p["code"] for p in current_packs] == ["deadpool"]

    # Card listing hides encounter and hidden cards by default
    cards_default = client.get("/api/v1/cards").json()
    assert cards_default["total"] == 4
    codes = {c["code"] for c in cards_default["items"]}
    assert "01001a" in codes
    assert "01001b" not in codes  # hidden alter-ego
    assert "01094" not in codes  # encounter villain

    # Encounter cards returned when requested
    cards_enc = client.get("/api/v1/cards?include_encounters=true&faction=encounter").json()
    assert cards_enc["total"] == 1
    assert cards_enc["items"][0]["name"] == "Rhino"

    # Card detail includes linked_card
    detail = client.get("/api/v1/cards/01001a").json()
    assert detail["name"] == "Spider-Man"
    assert detail["linked_card"]["code"] == "01001b"
    assert detail["linked_card"]["name"] == "Peter Parker"

    # Login via session endpoint -> now creator sees their own draft custom pack!
    login_res = client.post(
        "/api/v1/auth/login",
        data=json.dumps({"username": "creator1", "password": "secret-password-123"}),
        content_type="application/json",
    )
    assert login_res.status_code == 200
    assert login_res.json()["username"] == "creator1"

    me_res = client.get("/api/v1/auth/me").json()
    assert me_res["authenticated"] is True

    packs_creator = client.get("/api/v1/packs").json()
    assert "cc_creator1_daredevil" in {p["code"] for p in packs_creator}

    # OpenAPI schema is served cleanly for TS typegen
    openapi_res = client.get("/api/v1/openapi.json")
    assert openapi_res.status_code == 200
    assert openapi_res.json()["info"]["title"] == "MCCCDB v2 API"
