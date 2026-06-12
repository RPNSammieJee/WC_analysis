from django.db import models
from Team.models import Team
# Create your models here.


class Match(models.Model):
    """
    A single World Cup match, mirrored from football-data.org's match resource.

    `external_id` is football-data.org's own match id — we upsert on this
    field so re-running the sync command never creates duplicates.
    """

    STATUS_CHOICES = [
        ("SCHEDULED", "Scheduled"),
        ("TIMED", "Timed"),
        ("IN_PLAY", "In play"),
        ("PAUSED", "Paused"),
        ("FINISHED", "Finished"),
        ("POSTPONED", "Postponed"),
        ("SUSPENDED", "Suspended"),
        ("CANCELLED", "Cancelled"),
    ]

    WINNER_CHOICES = [
        ("HOME_TEAM", "Home team"),
        ("AWAY_TEAM", "Away team"),
        ("DRAW", "Draw"),
    ]

    external_id = models.IntegerField(unique=True)

    home_team = models.ForeignKey(Team, related_name="home_matches", on_delete=models.CASCADE)
    away_team = models.ForeignKey(Team, related_name="away_matches", on_delete=models.CASCADE)

    utc_date = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)

    stage = models.CharField(max_length=40, blank=True, null=True)   # e.g. GROUP_STAGE, ROUND_OF_16
    group_name = models.CharField(max_length=10, blank=True, null=True)  # e.g. "Group A"
    matchday = models.PositiveSmallIntegerField(blank=True, null=True)

    home_score = models.PositiveSmallIntegerField(blank=True, null=True)
    away_score = models.PositiveSmallIntegerField(blank=True, null=True)
    winner = models.CharField(max_length=10, choices=WINNER_CHOICES, blank=True, null=True)

    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["utc_date"]

    def __str__(self) -> str:
        return f"{self.home_team} vs {self.away_team} ({self.utc_date.date()})"

    @property
    def is_finished(self) -> bool:
        return self.status == "FINISHED"