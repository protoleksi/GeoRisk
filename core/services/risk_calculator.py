import math
from datetime import timedelta

from django.db import transaction
from django.db.models import Avg, Count, Max
from django.utils import timezone

from core.models import Earthquake, ReportEvent, RiskReport
from core.services.geo import build_bounding_box_filter, haversine_km

SECONDS_IN_DAY = 86400.0


class RiskCalculator:
    """Отбирает события в геозоне, рассчитывает индекс риска и пишет отчёт."""

    MAGNITUDE_BASE = 4.0
    MAGNITUDE_STEP = 0.5
    DEPTH_SCALE_KM = 70.0
    HALF_LIFE_DAYS = 7.0
    DISTANCE_FACTOR = 0.5
    INDEX_SCALE = 5.0

    LOW_THRESHOLD = 20.0
    MODERATE_THRESHOLD = 50.0
    HIGH_THRESHOLD = 75.0

    LEVEL_LOW = 'low'
    LEVEL_MODERATE = 'moderate'
    LEVEL_HIGH = 'high'
    LEVEL_CRITICAL = 'critical'

    LEVEL_LABELS = {
        LEVEL_LOW: 'Низкий',
        LEVEL_MODERATE: 'Умеренный',
        LEVEL_HIGH: 'Высокий',
        LEVEL_CRITICAL: 'Критический',
    }

    def select_events(self, zone, now):
        """Возвращает пары (Earthquake, distance_km) внутри радиуса зоны."""
        start_time = now - timedelta(days=zone.days_back)
        bbox_filter = build_bounding_box_filter(
            latitude=zone.latitude,
            longitude=zone.longitude,
            radius_km=zone.radius_km,
        )
        candidates = Earthquake.objects.filter(
            bbox_filter,
            magnitude__gte=zone.min_magnitude,
            occurred_at__gte=start_time,
        )

        selected = []
        for event in candidates:
            distance_km = haversine_km(
                zone.latitude,
                zone.longitude,
                event.latitude,
                event.longitude,
            )
            if distance_km <= zone.radius_km:
                selected.append((event, distance_km))
        return selected

    def event_weight(self, event, distance_km, radius_km, now):
        """Вычисляет вес одного события по магнитуде, глубине, дате и пути."""
        magnitude_weight = 10 ** (
            self.MAGNITUDE_STEP * (event.magnitude - self.MAGNITUDE_BASE)
        )
        depth_weight = 1.0 / (
            1.0 + max(0.0, event.depth_km) / self.DEPTH_SCALE_KM
        )
        age_seconds = max(0.0, (now - event.occurred_at).total_seconds())
        age_days = age_seconds / SECONDS_IN_DAY
        time_weight = 0.5 ** (age_days / self.HALF_LIFE_DAYS)
        distance_weight = 1.0 - self.DISTANCE_FACTOR * distance_km / radius_km
        return magnitude_weight * depth_weight * time_weight * distance_weight

    def calculate_index(self, raw_score):
        """Переводит сумму весов в индекс риска в диапазоне 0–100."""
        return 100.0 * (1.0 - math.exp(-raw_score / self.INDEX_SCALE))

    def get_level(self, risk_index):
        """Определяет текстовый уровень риска по значению индекса."""
        if risk_index < self.LOW_THRESHOLD:
            return self.LEVEL_LOW
        if risk_index < self.MODERATE_THRESHOLD:
            return self.LEVEL_MODERATE
        if risk_index < self.HIGH_THRESHOLD:
            return self.LEVEL_HIGH
        return self.LEVEL_CRITICAL

    def calculate(self, zone, now=None, is_partial_data=False):
        """Выполняет расчёт риска по зоне и сохраняет RiskReport в БД."""
        current_time = now if now is not None else timezone.now()

        with transaction.atomic():
            selected_events = self.select_events(zone, current_time)
            weighted_events = []
            raw_score = 0.0
            event_ids = []

            for event, distance_km in selected_events:
                weight = self.event_weight(
                    event=event,
                    distance_km=distance_km,
                    radius_km=zone.radius_km,
                    now=current_time,
                )
                weighted_events.append((event, distance_km, weight))
                raw_score += weight
                event_ids.append(event.pk)

            aggregates = Earthquake.objects.filter(
                pk__in=event_ids
            ).aggregate(
                events_count=Count('pk'),
                max_magnitude=Max('magnitude'),
                avg_depth_km=Avg('depth_km'),
            )

            risk_index = self.calculate_index(raw_score)
            risk_level = self.get_level(risk_index)

            report = RiskReport.objects.create(
                zone=zone,
                radius_km=zone.radius_km,
                min_magnitude=zone.min_magnitude,
                days_back=zone.days_back,
                events_count=aggregates['events_count'],
                max_magnitude=aggregates['max_magnitude'],
                avg_depth_km=aggregates['avg_depth_km'],
                risk_index=risk_index,
                risk_level=risk_level,
                is_partial_data=is_partial_data,
            )

            if weighted_events:
                report_events = [
                    ReportEvent(
                        report=report,
                        earthquake=event,
                        distance_km=distance_km,
                        weight=weight,
                    )
                    for event, distance_km, weight in weighted_events
                ]
                ReportEvent.objects.bulk_create(report_events)

        return report
