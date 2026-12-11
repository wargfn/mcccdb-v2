"""Django management command to import official marvelsdb-json-data or custom content JSON packs."""

from __future__ import annotations

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.cards.importer import import_marvelsdb_directory
from apps.cards.models import PackStatus


class Command(BaseCommand):
    help = "Import Marvel Champions card data from a marvelsdb-json-data or custom pack directory."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "path",
            type=str,
            help="Path to the JSON data repository (containing packs.json, pack/*.json, etc.)",
        )
        parser.add_argument(
            "--player-only",
            action="store_true",
            help="Skip *_encounter.json files and import only player cards.",
        )
        parser.add_argument(
            "--custom",
            action="store_true",
            help="Import as Custom Content (namespaced pack/card codes instead of official).",
        )
        parser.add_argument(
            "--creator",
            type=str,
            default=None,
            help="Creator username for custom content packs (required when using --custom).",
        )
        parser.add_argument(
            "--status",
            type=str,
            choices=[choice for choice, _ in PackStatus.choices],
            default=PackStatus.PUBLISHED,
            help="Initial publication status for custom content packs.",
        )

    def handle(self, *args, **options) -> None:
        root_dir = Path(options["path"])
        if not root_dir.exists():
            raise CommandError(f"Directory does not exist: {root_dir}")

        is_official = not options["custom"]
        creator = None
        if not is_official:
            username = options["creator"]
            if not username:
                raise CommandError("--creator <username> is required when importing with --custom.")
            creator = User.objects.filter(username=username).first()
            if creator is None:
                raise CommandError(f"Creator user '{username}' does not exist.")

        report = import_marvelsdb_directory(
            root_dir,
            player_only=options["player_only"],
            is_official=is_official,
            creator=creator,
            custom_status=options["status"],
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete: {report.packs} packs, {report.card_sets} sets, "
                f"{report.cards_created} cards created, {report.cards_updated} updated, "
                f"{report.duplicates_linked} duplicates, {report.back_links_resolved} back-links."
            )
        )
        for warning in report.warnings:
            self.stdout.write(self.style.WARNING(f"Warning: {warning}"))
