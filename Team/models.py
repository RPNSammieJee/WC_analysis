from django.db import models

# Create your models here.

class Team(models.Model):
    """
    A World Cup team, mirrored from football-data.org's team resource.

    `is_active` is what your elimination logic will flip to False once a
    team is knocked out — your /api/teams/?active=true endpoint and the
    prediction app's dropdowns will filter on this field.
    """

    external_id = models.IntegerField(unique=True)  # football-data.org team id
    name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=50, blank=True)
    tla = models.CharField(max_length=3, blank=True)  # three-letter abbreviation, e.g. "ARG"
    crest_url = models.URLField(blank=True)

    group_name = models.CharField(max_length=10, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    # Static fact, not derived from match data — fill in manually once.
    titles_won = models.PositiveSmallIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name