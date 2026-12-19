from django.core.management.base import BaseCommand, CommandError

from core.services.importer import import_earthquakes
from core.services.usgs_client import USGSClientError, fetch_earthquakes


class Command(BaseCommand):
    help = 'Загружает землетрясения из USGS API и сохраняет их в базу данных.'

    def add_arguments(self, parser):
        parser.add_argument('--lat', type=float, default=53.0)
        parser.add_argument('--lon', type=float, default=158.6)
        parser.add_argument('--radius', type=float, default=500)
        parser.add_argument('--min-mag', type=float, default=2.5)
        parser.add_argument('--days', type=int, default=30)

    def handle(self, *args, **options):
        try:
            events = fetch_earthquakes(
                latitude=options['lat'],
                longitude=options['lon'],
                radius_km=options['radius'],
                days_back=options['days'],
                min_magnitude=options['min_mag'],
            )
        except USGSClientError as exc:
            raise CommandError(str(exc)) from exc

        created, updated = import_earthquakes(events)
        self.stdout.write(
            f'Получено: {len(events)}, создано: {created}, '
            f'обновлено: {updated}'
        )
