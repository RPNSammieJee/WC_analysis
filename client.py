"""
Thin client around the football-data.org v4 API.

Handles:
- Auth via X-Auth-Token header
- Rate-limit awareness (reads the response headers football-data.org sends
  and pauses automatically if you're about to hit the per-minute limit)
- The two endpoints we need for Phase 1: World Cup teams + World Cup matches

Usage:
    client = FootballDataClient()
    teams = client.get_world_cup_teams()
    matches = client.get_world_cup_matches(status="SCHEDULED")
"""

import os
import time
import logging
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("BASE_URL")
WORLD_CUP_CODE = os.getenv("WORLD_CUP_CODE")


logger = logging.getLogger(__name__)


class FootballDataClient:
    def __init__(self, token: str | None = None, min_remaining_requests: int = 2):
        """
        token: your X-Auth-Token. If not passed, read from the
               FOOTBALL_DATA_API_TOKEN environment variable.
        min_remaining_requests: if the API tells us we have this many (or fewer)
               requests left in the current minute, we sleep before continuing.
        """
        self.token = token or os.environ.get("FOOTBALL_DATA_API_TOKEN")
        if not self.token:
            raise ValueError(
                "No API token found. Set FOOTBALL_DATA_API_TOKEN as an "
                "environment variable (see .env.example)."
            )
        self.session = requests.Session()
        self.session.headers.update({"X-Auth-Token": self.token})
        self.min_remaining_requests = min_remaining_requests

    def _get(self, path: str, params: dict | None = None) -> dict:
        url = f"{BASE_URL}{path}"
        response = self.session.get(url, params=params, timeout=30)
        self._respect_rate_limit(response)

        if response.status_code == 429:
            # Hard rate-limit hit despite our precautions: back off hard and retry once.
            logger.warning("Hit 429 Too Many Requests, sleeping 60s and retrying.")
            time.sleep(60)
            response = self.session.get(url, params=params, timeout=30)
            self._respect_rate_limit(response)

        response.raise_for_status()
        return response.json()

    def _respect_rate_limit(self, response: requests.Response) -> None:
        """
        football-data.org sends headers indicating how many requests you have
        left in the current minute window. If we're getting close, pause
        until the window resets rather than risk a 429.
        """
        remaining = response.headers.get("X-Requests-Available-Minute")
        if remaining is None:
            return
        try:
            remaining = int(remaining)
        except ValueError:
            return

        if remaining <= self.min_remaining_requests:
            logger.info(
                "Only %s requests left this minute, pausing 60s before continuing.",
                remaining,
            )
            time.sleep(60)

    # ------------------------------------------------------------------
    # World Cup specific calls
    # ------------------------------------------------------------------

    def get_world_cup_teams(self) -> dict:
        """All teams currently registered for the World Cup competition."""
        return self._get(f"/competitions/{WORLD_CUP_CODE}/teams")

    def get_world_cup_matches(
        self,
        status: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> dict:
        """
        World Cup matches. Optional filters:
          status: 'SCHEDULED', 'LIVE', 'IN_PLAY', 'PAUSED', 'FINISHED', etc.
          date_from / date_to: 'YYYY-MM-DD' strings
        """
        params = {}
        if status:
            params["status"] = status
        if date_from:
            params["dateFrom"] = date_from
        if date_to:
            params["dateTo"] = date_to
        return self._get(f"/competitions/{WORLD_CUP_CODE}/matches", params=params)

    def get_world_cup_standings(self) -> dict:
        """Group-stage standings, if available for this competition tier."""
        return self._get(f"/competitions/{WORLD_CUP_CODE}/standings")