"""Catalog, Pack, and Card REST endpoints (/api/v1/*)."""

from __future__ import annotations

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from ninja import Query, Router

from apps.cards.models import (
    Card,
    CardSet,
    CardType,
    Faction,
    Pack,
    PackStatus,
    PackType,
    SubType,
)
from apps.cards.schemas import (
    CardDetailOut,
    CardSetOut,
    CardSummaryOut,
    FactionOut,
    PackSummaryOut,
    PaginatedCardsOut,
    RefItemOut,
)

router = Router()


def _visible_packs_qs(request):
    """Return all official + published custom packs (plus own drafts if authenticated)."""
    qs = Pack.objects.select_related("pack_type", "creator").annotate(known_cards=Count("cards"))
    if request.user.is_authenticated:
        return qs.filter(
            Q(is_official=True) | Q(status=PackStatus.PUBLISHED) | Q(creator=request.user)
        )
    return qs.filter(Q(is_official=True) | Q(status=PackStatus.PUBLISHED))


def _serialize_pack(pack: Pack) -> PackSummaryOut:
    return PackSummaryOut(
        code=pack.code,
        name=pack.name,
        pack_type_code=pack.pack_type.code if pack.pack_type else None,
        pack_type_name=pack.pack_type.name if pack.pack_type else None,
        position=pack.position,
        size=pack.size,
        known_cards=getattr(pack, "known_cards", pack.cards.count()),
        wave=pack.wave,
        legacy=pack.legacy,
        date_release=pack.date_release,
        is_official=pack.is_official,
        status=pack.status,
        is_curated=pack.is_curated,
        creator_username=pack.creator.username if pack.creator else None,
        version=pack.version,
        description=pack.description,
        updated_at=pack.updated_at,
    )


def _serialize_card_summary(card: Card) -> CardSummaryOut:
    return CardSummaryOut(
        code=card.code,
        name=card.name,
        subname=card.subname,
        pack_code=card.pack.code,
        pack_name=card.pack.name,
        faction_code=card.faction.code,
        faction_name=card.faction.name,
        faction2_code=card.faction2.code if card.faction2 else None,
        type_code=card.type.code,
        type_name=card.type.name,
        subtype_code=card.subtype.code if card.subtype else None,
        card_set_code=card.card_set.code if card.card_set else None,
        card_set_name=card.card_set.name if card.card_set else None,
        position=card.position,
        quantity=card.quantity,
        deck_limit=card.deck_limit,
        cost=card.cost,
        cost_star=card.cost_star,
        cost_per_hero=card.cost_per_hero,
        resource_physical=card.resource_physical,
        resource_mental=card.resource_mental,
        resource_energy=card.resource_energy,
        resource_wild=card.resource_wild,
        traits=card.traits,
        text=card.text,
        is_unique=card.is_unique,
        double_sided=card.double_sided,
        hidden=card.hidden,
        permanent=card.permanent,
        is_official=card.is_official,
        linked_to_code=card.linked_to.code if card.linked_to else None,
        duplicate_of_code=card.duplicate_of.code if card.duplicate_of else None,
        image_url=card.image.url if card.image else None,
    )


def _serialize_card_detail(card: Card) -> CardDetailOut:
    summary = _serialize_card_summary(card)
    linked_card = _serialize_card_summary(card.linked_to) if card.linked_to else None
    return CardDetailOut(
        **summary.model_dump(),
        flavor=card.flavor,
        errata=card.errata,
        illustrator=card.illustrator,
        back_name=card.back_name,
        back_text=card.back_text,
        back_flavor=card.back_flavor,
        back_image_url=card.back_image.url if card.back_image else None,
        hand_size=card.hand_size,
        health=card.health,
        health_per_hero=card.health_per_hero,
        health_per_group=card.health_per_group,
        health_star=card.health_star,
        thwart=card.thwart,
        thwart_cost=card.thwart_cost,
        thwart_star=card.thwart_star,
        attack=card.attack,
        attack_cost=card.attack_cost,
        attack_star=card.attack_star,
        defense=card.defense,
        defense_cost=card.defense_cost,
        defense_star=card.defense_star,
        recover=card.recover,
        recover_cost=card.recover_cost,
        recover_star=card.recover_star,
        scheme=card.scheme,
        scheme_star=card.scheme_star,
        boost=card.boost,
        boost_star=card.boost_star,
        boost_text=card.boost_text,
        stage=card.stage,
        base_threat=card.base_threat,
        base_threat_fixed=card.base_threat_fixed,
        base_threat_per_group=card.base_threat_per_group,
        base_threat_star=card.base_threat_star,
        escalation_threat=card.escalation_threat,
        escalation_threat_fixed=card.escalation_threat_fixed,
        escalation_threat_star=card.escalation_threat_star,
        threat=card.threat,
        threat_fixed=card.threat_fixed,
        threat_per_group=card.threat_per_group,
        threat_star=card.threat_star,
        scheme_crisis=card.scheme_crisis,
        scheme_acceleration=card.scheme_acceleration,
        scheme_amplify=card.scheme_amplify,
        scheme_hazard=card.scheme_hazard,
        octgn_id=card.octgn_id,
        deck_requirements=card.deck_requirements,
        deck_options=card.deck_options,
        restrictions=card.restrictions,
        meta=card.meta,
        creator_username=card.creator.username if card.creator else None,
        linked_card=linked_card,
    )


@router.get("/catalog/factions", response=list[FactionOut], tags=["Catalog"])
def list_factions(request):
    return [
        FactionOut(code=f.code, name=f.name, is_primary=f.is_primary, color=f.color)
        for f in Faction.objects.all()
    ]


@router.get("/catalog/types", response=list[RefItemOut], tags=["Catalog"])
def list_card_types(request):
    return [RefItemOut(code=t.code, name=t.name) for t in CardType.objects.all()]


@router.get("/catalog/subtypes", response=list[RefItemOut], tags=["Catalog"])
def list_subtypes(request):
    return [RefItemOut(code=s.code, name=s.name) for s in SubType.objects.all()]


@router.get("/catalog/pack-types", response=list[RefItemOut], tags=["Catalog"])
def list_pack_types(request):
    return [RefItemOut(code=pt.code, name=pt.name) for pt in PackType.objects.all()]


@router.get("/catalog/card-sets", response=list[CardSetOut], tags=["Catalog"])
def list_card_sets(request, official_only: bool = False):
    qs = CardSet.objects.select_related("cardset_type")
    if official_only:
        qs = qs.filter(is_official=True)
    return [
        CardSetOut(
            code=cs.code,
            name=cs.name,
            cardset_type_code=cs.cardset_type.code if cs.cardset_type else None,
            parent_code=cs.parent_code,
            is_official=cs.is_official,
        )
        for cs in qs
    ]


@router.get("/packs", response=list[PackSummaryOut], tags=["Packs"])
def list_packs(
    request,
    official_only: bool = False,
    custom_only: bool = False,
    curated_only: bool = False,
    legacy: bool | None = None,
):
    qs = _visible_packs_qs(request)
    if official_only:
        qs = qs.filter(is_official=True)
    if custom_only:
        qs = qs.filter(is_official=False)
    if curated_only:
        qs = qs.filter(is_curated=True)
    if legacy is not None:
        qs = qs.filter(legacy=legacy)
    return [_serialize_pack(pack) for pack in qs]


@router.get("/packs/{code}", response=PackSummaryOut, tags=["Packs"])
def get_pack(request, code: str):
    pack = get_object_or_404(_visible_packs_qs(request), code=code)
    return _serialize_pack(pack)


@router.get("/cards", response=PaginatedCardsOut, tags=["Cards"])
def list_cards(
    request,
    q: str | None = Query(None, description="Text search across name, traits, and card text"),
    pack: str | None = None,
    faction: str | None = None,
    type: str | None = None,
    card_set: str | None = None,
    official_only: bool = False,
    custom_only: bool = False,
    include_encounters: bool = False,
    include_hidden: bool = False,
    legacy: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    visible_packs = _visible_packs_qs(request).values_list("id", flat=True)
    qs = (
        Card.objects.filter(pack_id__in=visible_packs)
        .select_related(
            "pack",
            "faction",
            "faction2",
            "type",
            "subtype",
            "card_set",
            "linked_to",
            "duplicate_of",
        )
    )

    if not include_hidden:
        qs = qs.filter(hidden=False)
    if not include_encounters:
        qs = qs.exclude(faction__code="encounter")
    if official_only:
        qs = qs.filter(is_official=True)
    if custom_only:
        qs = qs.filter(is_official=False)
    if legacy is not None:
        qs = qs.filter(pack__legacy=legacy)
    if pack:
        qs = qs.filter(pack__code=pack)
    if faction:
        qs = qs.filter(Q(faction__code=faction) | Q(faction2__code=faction))
    if type:
        qs = qs.filter(type__code=type)
    if card_set:
        qs = qs.filter(card_set__code=card_set)
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(subname__icontains=q)
            | Q(traits__icontains=q)
            | Q(text__icontains=q)
        )

    total = qs.count()
    offset = (page - 1) * page_size
    items = [_serialize_card_summary(c) for c in qs[offset : offset + page_size]]
    return PaginatedCardsOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/cards/{code}", response=CardDetailOut, tags=["Cards"])
def get_card(request, code: str):
    visible_packs = _visible_packs_qs(request).values_list("id", flat=True)
    card = get_object_or_404(
        Card.objects.filter(pack_id__in=visible_packs).select_related(
            "pack",
            "faction",
            "faction2",
            "type",
            "subtype",
            "card_set",
            "linked_to",
            "linked_to__pack",
            "linked_to__faction",
            "linked_to__faction2",
            "linked_to__type",
            "linked_to__subtype",
            "linked_to__card_set",
            "duplicate_of",
            "creator",
        ),
        code=code,
    )
    return _serialize_card_detail(card)
