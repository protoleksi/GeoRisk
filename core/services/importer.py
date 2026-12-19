from django.db import transaction

from core.models import Earthquake


def import_earthquakes(
    events,
    source=Earthquake.Source.USGS,
) -> tuple[int, int]:
    """Сохраняет события без дублей и возвращает (создано, обновлено)."""
    created_count = 0
    updated_count = 0

    with transaction.atomic():
        for event in events:
            _, created = Earthquake.objects.update_or_create(
                source=source,
                external_id=event.external_id,
                defaults={
                    'magnitude': event.magnitude,
                    'depth_km': event.depth_km,
                    'latitude': event.latitude,
                    'longitude': event.longitude,
                    'occurred_at': event.occurred_at,
                    'place': event.place,
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

    return created_count, updated_count
