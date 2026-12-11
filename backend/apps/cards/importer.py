"""Idempotent importer for official marvelsdb-json-data and custom content JSON packs."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from django.db import transaction

from apps.accounts.models import User
from apps.cards.models import (
    Card,
    CardSet,
    CardSetType,
    CardType,
    Faction,
    Pack,
    PackStatus,
    PackType,
    SubType,
    Taboo,
    make_custom_pack_code,
    slug_segment,
)

# Card scalar fields copied directly from marvelsdb-json-data entries
CARD_SCALAR_FIELDS: tuple[str, ...] = (
    "position",
    "set_position",
    "quantity",
    "deck_limit",
    "name",
    "subname",
    "traits",
    "text",
    "flavor",
    "errata",
    "illustrator",
    "double_sided",
    "back_name",
    "back_text",
    "back_flavor",
    "cost",
    "cost_per_hero",
    "cost_star",
    "resource_physical",
    "resource_mental",
    "resource_energy",
    "resource_wild",
    "hand_size",
    "health",
    "health_per_hero",
    "health_per_group",
    "health_star",
    "thwart",
    "thwart_cost",
    "thwart_star",
    "attack",
    "attack_cost",
    "attack_star",
    "defense",
    "defense_cost",
    "defense_star",
    "recover",
    "recover_cost",
    "recover_star",
    "scheme",
    "scheme_star",
    "boost",
    "boost_star",
    "boost_text",
    "stage",
    "base_threat",
    "base_threat_fixed",
    "base_threat_per_group",
    "base_threat_star",
    "escalation_threat",
    "escalation_threat_fixed",
    "escalation_threat_star",
    "threat",
    "threat_fixed",
    "threat_per_group",
    "threat_star",
    "scheme_crisis",
    "scheme_acceleration",
    "scheme_amplify",
    "scheme_hazard",
    "is_unique",
    "hidden",
    "permanent",
    "octgn_id",
    "deck_requirements",
    "deck_options",
    "restrictions",
    "meta",
)

# Fields inherited from the canonical original card when a JSON entry only specifies `duplicate_of`
DUPLICATE_INHERITABLE_FIELDS: tuple[str, ...] = tuple(
    f for f in CARD_SCALAR_FIELDS if f not in {"position", "set_position", "quantity", "octgn_id"}
)

BOOLEAN_FIELDS: frozenset[str] = frozenset(
    {
        "double_sided",
        "cost_per_hero",
        "cost_star",
        "health_per_hero",
        "health_per_group",
        "health_star",
        "thwart_star",
        "attack_star",
        "defense_star",
        "recover_star",
        "scheme_star",
        "boost_star",
        "base_threat_fixed",
        "base_threat_per_group",
        "base_threat_star",
        "escalation_threat_fixed",
        "escalation_threat_star",
        "threat_fixed",
        "threat_per_group",
        "threat_star",
        "is_unique",
        "hidden",
        "permanent",
    }
)

STRING_FIELDS: frozenset[str] = frozenset(
    {
        "name",
        "subname",
        "traits",
        "text",
        "flavor",
        "errata",
        "illustrator",
        "back_name",
        "back_text",
        "back_flavor",
        "boost_text",
        "stage",
        "octgn_id",
    }
)


@dataclass
class ImportReport:
    factions: int = 0
    types: int = 0
    subtypes: int = 0
    pack_types: int = 0
    set_types: int = 0
    card_sets: int = 0
    packs: int = 0
    cards_created: int = 0
    cards_updated: int = 0
    duplicates_linked: int = 0
    back_links_resolved: int = 0
    taboos: int = 0
    warnings: list[str] = field(default_factory=list)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _normalize_card_value(field_name: str, raw: Any) -> Any:
    if field_name in BOOLEAN_FIELDS:
        return bool(raw)
    if field_name in STRING_FIELDS:
        return "" if raw is None else str(raw)
    return raw


def _namespace_code(raw_code: str, creator: User | None, is_official: bool) -> str:
    if is_official:
        return raw_code
    prefix = f"cc_{slug_segment(creator.username) if creator else 'community'}_"
    if raw_code.startswith(prefix):
        return raw_code
    return f"{prefix}{slug_segment(raw_code)}"


@transaction.atomic
def import_marvelsdb_directory(
    root_dir: Path,
    *,
    player_only: bool = False,
    is_official: bool = True,
    creator: User | None = None,
    custom_status: str = PackStatus.PUBLISHED,
) -> ImportReport:
    """Import a marvelsdb-json-data style directory (official or custom content)."""
    root = Path(root_dir)
    if not root.exists():
        raise FileNotFoundError(f"Import directory not found: {root}")

    report = ImportReport()

    # 1. Reference tables (optional for custom pack-only imports)
    if (factions_file := root / "factions.json").exists():
        for row in _read_json(factions_file):
            Faction.objects.update_or_create(
                code=row["code"],
                defaults={
                    "name": row["name"],
                    "is_primary": bool(row.get("is_primary", True)),
                    "color": row.get("color") or "",
                },
            )
            report.factions += 1

    if (types_file := root / "types.json").exists():
        for row in _read_json(types_file):
            CardType.objects.update_or_create(code=row["code"], defaults={"name": row["name"]})
            report.types += 1

    if (subtypes_file := root / "subtypes.json").exists():
        for row in _read_json(subtypes_file):
            SubType.objects.update_or_create(code=row["code"], defaults={"name": row["name"]})
            report.subtypes += 1

    if (packtypes_file := root / "packtypes.json").exists():
        for row in _read_json(packtypes_file):
            PackType.objects.update_or_create(code=row["code"], defaults={"name": row["name"]})
            report.pack_types += 1

    if (settypes_file := root / "settypes.json").exists():
        for row in _read_json(settypes_file):
            CardSetType.objects.update_or_create(code=row["code"], defaults={"name": row["name"]})
            report.set_types += 1

    # Cache reference lookups
    factions = {obj.code: obj for obj in Faction.objects.all()}
    card_types = {obj.code: obj for obj in CardType.objects.all()}
    subtypes = {obj.code: obj for obj in SubType.objects.all()}
    pack_types = {obj.code: obj for obj in PackType.objects.all()}
    set_types = {obj.code: obj for obj in CardSetType.objects.all()}

    # Track remapped codes when importing custom content with creator namespaces
    set_code_map: dict[str, str] = {}
    pack_code_map: dict[str, str] = {}
    card_code_map: dict[str, str] = {}

    if (sets_file := root / "sets.json").exists():
        for row in _read_json(sets_file):
            raw_code = row["code"]
            code = _namespace_code(raw_code, creator, is_official)
            set_code_map[raw_code] = code
            parent_raw = row.get("parent_code") or ""
            parent_code = (
                set_code_map.get(parent_raw, _namespace_code(parent_raw, creator, is_official))
                if parent_raw
                else ""
            )
            CardSet.objects.update_or_create(
                code=code,
                defaults={
                    "name": row["name"],
                    "cardset_type": set_types.get(row.get("card_set_type_code")),
                    "parent_code": parent_code,
                    "is_official": is_official,
                    "creator": None if is_official else creator,
                },
            )
            report.card_sets += 1

    card_sets = {obj.code: obj for obj in CardSet.objects.all()}

    if (packs_file := root / "packs.json").exists():
        for row in _read_json(packs_file):
            raw_code = row["code"]
            if is_official:
                code = raw_code
            else:
                code = (
                    raw_code
                    if creator is None
                    else make_custom_pack_code(creator.username, raw_code)
                )
            pack_code_map[raw_code] = code
            Pack.objects.update_or_create(
                code=code,
                defaults={
                    "name": row["name"],
                    "pack_type": pack_types.get(row.get("pack_type_code")),
                    "position": int(row.get("position") or 0),
                    "size": int(row.get("size") or 0),
                    "wave": row.get("wave"),
                    "legacy": bool(row.get("legacy", False)),
                    "cgdb_id": row.get("cgdb_id"),
                    "date_release": _parse_date(row.get("date_release")),
                    "is_official": is_official,
                    "creator": None if is_official else creator,
                    "status": PackStatus.PUBLISHED if is_official else custom_status,
                    "description": row.get("description") or "",
                    "version": row.get("version") or "1.0.0",
                },
            )
            report.packs += 1

    packs = {obj.code: obj for obj in Pack.objects.all()}

    # 2. Import cards from pack/*.json (pass 1: base cards, pass 2: duplicates & back_links)
    pack_dir = root / "pack"
    pending_duplicates: list[tuple[dict[str, Any], Pack]] = []
    pending_back_links: list[tuple[str, str]] = []

    if pack_dir.exists():
        for json_file in sorted(pack_dir.glob("*.json")):
            stem = json_file.stem
            if player_only and "_encounter" in stem:
                continue

            raw_pack_code = stem.replace("_encounter", "")
            resolved_pack_code = pack_code_map.get(raw_pack_code, raw_pack_code)
            default_pack = packs.get(resolved_pack_code)

            rows = _read_json(json_file)
            for row in rows:
                row_pack_raw = row.get("pack_code") or raw_pack_code
                pack = packs.get(pack_code_map.get(row_pack_raw, row_pack_raw)) or default_pack
                if pack is None:
                    report.warnings.append(
                        f"Skipping card {row.get('code')} in {json_file.name}: unknown pack '{row_pack_raw}'"
                    )
                    continue

                raw_code = str(row["code"])
                code = _namespace_code(raw_code, creator, is_official)
                card_code_map[raw_code] = code

                # Duplicate reprints without full card fields are resolved in Pass 2
                if row.get("duplicate_of") and not row.get("name"):
                    pending_duplicates.append((row, pack))
                    continue

                faction = factions.get(row.get("faction_code"))
                card_type = card_types.get(row.get("type_code"))
                if faction is None or card_type is None:
                    report.warnings.append(
                        f"Skipping card {raw_code}: missing faction ({row.get('faction_code')}) or type ({row.get('type_code')})"
                    )
                    continue

                raw_set_code = row.get("set_code")
                card_set = None
                if raw_set_code:
                    card_set = card_sets.get(set_code_map.get(raw_set_code, raw_set_code))

                defaults: dict[str, Any] = {
                    "pack": pack,
                    "card_set": card_set,
                    "type": card_type,
                    "subtype": subtypes.get(row.get("subtype_code")),
                    "faction": faction,
                    "faction2": factions.get(row.get("faction2_code")),
                    "is_official": is_official,
                    "creator": None if is_official else creator,
                }
                for field_name in CARD_SCALAR_FIELDS:
                    if field_name in row:
                        defaults[field_name] = _normalize_card_value(field_name, row[field_name])

                # Defaults for required fields
                defaults.setdefault("position", 0)
                defaults.setdefault("quantity", 1)
                defaults.setdefault("name", raw_code)

                _, created = Card.objects.update_or_create(code=code, defaults=defaults)
                if created:
                    report.cards_created += 1
                else:
                    report.cards_updated += 1

                if row.get("back_link"):
                    pending_back_links.append((code, str(row["back_link"])))

    # Pass 2A: Resolve duplicate reprints (inheriting fields from canonical card)
    for row, pack in pending_duplicates:
        raw_code = str(row["code"])
        code = card_code_map.get(raw_code, _namespace_code(raw_code, creator, is_official))
        raw_target = str(row["duplicate_of"])
        target_code = card_code_map.get(raw_target, raw_target)
        original = Card.objects.filter(code=target_code).first()
        if original is None:
            report.warnings.append(
                f"Skipping duplicate card {raw_code}: target '{raw_target}' not found"
            )
            continue

        raw_set_code = row.get("set_code")
        card_set = (
            card_sets.get(set_code_map.get(raw_set_code, raw_set_code))
            if raw_set_code
            else original.card_set
        )
        defaults = {
            "pack": pack,
            "card_set": card_set,
            "type": original.type,
            "subtype": original.subtype,
            "faction": original.faction,
            "faction2": original.faction2,
            "duplicate_of": original,
            "position": int(row.get("position") or 0),
            "set_position": row.get("set_position"),
            "quantity": int(row.get("quantity") or original.quantity),
            "octgn_id": str(row.get("octgn_id") or ""),
            "is_official": is_official,
            "creator": None if is_official else creator,
        }
        for field_name in DUPLICATE_INHERITABLE_FIELDS:
            if field_name in row:
                defaults[field_name] = _normalize_card_value(field_name, row[field_name])
            else:
                defaults[field_name] = getattr(original, field_name)

        _, created = Card.objects.update_or_create(code=code, defaults=defaults)
        if created:
            report.cards_created += 1
        else:
            report.cards_updated += 1
        report.duplicates_linked += 1

    # Pass 2B: Resolve double-sided back_link references
    for card_code, raw_target_code in pending_back_links:
        target_code = card_code_map.get(raw_target_code, raw_target_code)
        target = Card.objects.filter(code=target_code).first()
        if target is None:
            report.warnings.append(
                f"Card {card_code}: back_link target '{raw_target_code}' not found"
            )
            continue
        Card.objects.filter(code=card_code).update(linked_to=target)
        report.back_links_resolved += 1

    # 3. Optional Taboos
    if (taboos_file := root / "taboos.json").exists():
        for row in _read_json(taboos_file):
            Taboo.objects.update_or_create(
                code=row["code"],
                defaults={
                    "name": row["name"],
                    "date_start": _parse_date(row.get("date_start")),
                    "active": bool(row.get("active", False)),
                    "cards": row.get("cards") or [],
                },
            )
            report.taboos += 1

    return report
