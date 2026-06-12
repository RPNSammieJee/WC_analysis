"""
Management command: pulls World Cup teams and matches from football-data.org
and upserts them into the database.

Run it with:
    python manage.py sync_world_cup_data

Run it again any time — it's safe to re-run. Existing teams/matches are
matched on their `external_id` and updated in place, nothing is duplicated.

This is the command your Celery Beat schedule will call periodically once
you wire that up in Phase 2.
"""

from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime

from Team.models import Team
from Football_base.models import Match
from .client import FootballDataClient


class Command(BaseCommand):
    help = "Sync World Cup teams and matches from football-data.org"

    def handle(self, *args, **options):
        client = FootballDataClient()

        self._sync_teams(client)
        self._sync_matches(client)

    # ------------------------------------------------------------------

    def _sync_teams(self, client: FootballDataClient) -> None:
        self.stdout.write("Fetching World Cup teams...")
        data = client.get_world_cup_teams()
        teams = data.get("teams", [])

        for t in teams:
            Team.objects.update_or_create(
                external_id=t["id"],
                defaults={
                    "name": t["name"],
                    "short_name": t.get("shortName", "") or "",
                    "tla": t.get("tla", "") or "",
                    "crest_url": t.get("crest", "") or "",
                },
            )

        self.stdout.write(self.style.SUCCESS(f"Synced {len(teams)} teams."))

    def _sync_matches(self, client: FootballDataClient) -> None:
        self.stdout.write("Fetching World Cup matches...")
        data = client.get_world_cup_matches()
        matches = data.get("matches", [])

        synced = 0
        skipped = 0

        for m in matches:
            home_team = Team.objects.filter(external_id=m["homeTeam"]["id"]).first()
            away_team = Team.objects.filter(external_id=m["awayTeam"]["id"]).first()

            if not home_team or not away_team:
                skipped += 1
                continue

            score = m.get("score", {})
            full_time = score.get("fullTime", {})

            Match.objects.update_or_create(
                external_id=m["id"],
                defaults={
                    "home_team": home_team,
                    "away_team": away_team,
                    "utc_date": parse_datetime(m["utcDate"]),
                    "status": m["status"],
                    "stage": m.get("stage"),
                    "group_name": m.get("group"),
                    "matchday": m.get("matchday"),
                    "home_score": full_time.get("home"),
                    "away_score": full_time.get("away"),
                    "winner": score.get("winner"),
                },
            )
            synced += 1

        self.stdout.write(
            self.style.SUCCESS(f"Synced {synced} matches ({skipped} skipped, teams not yet known).")
        )