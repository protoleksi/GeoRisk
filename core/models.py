from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class WatchZone(models.Model):
    name = models.CharField(max_length=100)
    latitude = models.FloatField(
        validators=[MinValueValidator(-90), MaxValueValidator(90)]
    )
    longitude = models.FloatField(
        validators=[MinValueValidator(-180), MaxValueValidator(180)]
    )
    radius_km = models.FloatField(
        validators=[MinValueValidator(1), MaxValueValidator(2000)]
    )
    min_magnitude = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(10)]
    )
    days_back = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='watch_zones',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Earthquake(models.Model):
    class Source(models.TextChoices):
        USGS = 'usgs', 'USGS'
        DEMO = 'demo', 'Демонстрационные данные'

    source = models.CharField(max_length=10, choices=Source.choices)
    external_id = models.CharField(max_length=100)
    magnitude = models.FloatField()
    depth_km = models.FloatField()
    latitude = models.FloatField()
    longitude = models.FloatField()
    occurred_at = models.DateTimeField()
    place = models.CharField(max_length=255)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('source', 'external_id'),
                name='unique_earthquake_source_external_id',
            ),
        ]

    def __str__(self):
        return f'{self.magnitude} — {self.place}'


class RiskReport(models.Model):
    zone = models.ForeignKey(
        WatchZone,
        on_delete=models.CASCADE,
        related_name='reports',
    )
    radius_km = models.FloatField()
    min_magnitude = models.FloatField()
    days_back = models.PositiveSmallIntegerField()
    events_count = models.PositiveIntegerField()
    max_magnitude = models.FloatField(null=True, blank=True)
    avg_depth_km = models.FloatField(null=True, blank=True)
    risk_index = models.FloatField()
    risk_level = models.CharField(max_length=20)
    is_partial_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    events = models.ManyToManyField(
        Earthquake,
        through='ReportEvent',
        related_name='reports',
    )

    def __str__(self):
        return f'Отчёт {self.pk} — {self.zone}'


class ReportEvent(models.Model):
    report = models.ForeignKey(
        RiskReport,
        on_delete=models.CASCADE,
        related_name='report_events',
    )
    earthquake = models.ForeignKey(
        Earthquake,
        on_delete=models.CASCADE,
        related_name='report_events',
    )
    distance_km = models.FloatField()
    weight = models.FloatField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('report', 'earthquake'),
                name='unique_report_earthquake',
            ),
        ]

    def __str__(self):
        return f'{self.earthquake} в отчёте {self.report_id}'
