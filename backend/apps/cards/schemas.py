"""Pydantic v2 response schemas for the card catalog & custom content API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from ninja import Schema


class RefItemOut(Schema):
    code: str
    name: str


class FactionOut(RefItemOut):
    is_primary: bool
    color: str


class CardSetOut(RefItemOut):
    cardset_type_code: str | None = None
    parent_code: str = ""
    is_official: bool = True


class PackSummaryOut(Schema):
    code: str
    name: str
    pack_type_code: str | None = None
    pack_type_name: str | None = None
    position: int
    size: int
    known_cards: int
    wave: int | None = None
    legacy: bool
    date_release: date | None = None
    is_official: bool
    status: str
    is_curated: bool
    creator_username: str | None = None
    version: str
    description: str = ""
    updated_at: datetime


class CardSummaryOut(Schema):
    code: str
    name: str
    subname: str = ""
    pack_code: str
    pack_name: str
    faction_code: str
    faction_name: str
    faction2_code: str | None = None
    type_code: str
    type_name: str
    subtype_code: str | None = None
    card_set_code: str | None = None
    card_set_name: str | None = None
    position: int
    quantity: int
    deck_limit: int | None = None
    cost: int | None = None
    cost_star: bool = False
    cost_per_hero: bool = False
    resource_physical: int | None = None
    resource_mental: int | None = None
    resource_energy: int | None = None
    resource_wild: int | None = None
    traits: str = ""
    text: str = ""
    is_unique: bool = False
    double_sided: bool = False
    hidden: bool = False
    permanent: bool = False
    is_official: bool = True
    linked_to_code: str | None = None
    duplicate_of_code: str | None = None
    image_url: str | None = None


class CardDetailOut(CardSummaryOut):
    flavor: str = ""
    errata: str = ""
    illustrator: str = ""
    back_name: str = ""
    back_text: str = ""
    back_flavor: str = ""
    back_image_url: str | None = None
    hand_size: int | None = None
    health: int | None = None
    health_per_hero: bool = False
    health_per_group: bool = False
    health_star: bool = False
    thwart: int | None = None
    thwart_cost: int | None = None
    thwart_star: bool = False
    attack: int | None = None
    attack_cost: int | None = None
    attack_star: bool = False
    defense: int | None = None
    defense_cost: int | None = None
    defense_star: bool = False
    recover: int | None = None
    recover_cost: int | None = None
    recover_star: bool = False
    scheme: int | None = None
    scheme_star: bool = False
    boost: int | None = None
    boost_star: bool = False
    boost_text: str = ""
    stage: str = ""
    base_threat: int | None = None
    base_threat_fixed: bool = False
    base_threat_per_group: bool = False
    base_threat_star: bool = False
    escalation_threat: int | None = None
    escalation_threat_fixed: bool = False
    escalation_threat_star: bool = False
    threat: int | None = None
    threat_fixed: bool = False
    threat_per_group: bool = False
    threat_star: bool = False
    scheme_crisis: int | None = None
    scheme_acceleration: int | None = None
    scheme_amplify: int | None = None
    scheme_hazard: int | None = None
    octgn_id: str = ""
    deck_requirements: Any = None
    deck_options: Any = None
    restrictions: Any = None
    meta: Any = None
    creator_username: str | None = None
    linked_card: CardSummaryOut | None = None


class PaginatedCardsOut(Schema):
    total: int
    page: int
    page_size: int
    items: list[CardSummaryOut]
