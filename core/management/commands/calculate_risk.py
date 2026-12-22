from django.core.management.base import BaseCommand, CommandError

from core.models import WatchZone
from core.services.risk_calculator import RiskCalculator


class Command(BaseCommand):
    help = 'Рассчитывает индекс сейсмического риска для указанной геозоны.'

    def add_arguments(self, parser):
        parser.add_argument('--zone', type=int, required=True)

    def handle(self, *args, **options):
        zone_id = options['zone']
        try:
            zone = WatchZone.objects.get(pk=zone_id)
        except WatchZone.DoesNotExist as exc:
            raise CommandError(f'Зона с id={zone_id} не найдена.') from exc

        report = RiskCalculator().calculate(zone)
        max_magnitude_display = (
            f'{report.max_magnitude:.1f}'
            if report.max_magnitude is not None
            else 'нет'
        )
        self.stdout.write(
            f'Отчёт #{report.pk}: событий — {report.events_count}, '
            f'макс. магнитуда — {max_magnitude_display}, '
            f'индекс — {report.risk_index:.1f}, уровень — {report.risk_level}'
        )
