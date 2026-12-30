from django.db.models import Avg, Count, Max

from core.models import WatchZone

DEFAULT_ORDERING = '-created_at'
ALLOWED_ORDERINGS = (
    'created_at',
    '-created_at',
    'risk_index',
    '-risk_index',
    'max_magnitude',
    '-max_magnitude',
)


def filter_reports(zone, risk_level='', ordering=DEFAULT_ORDERING):
    """Возвращает отчёты зоны с учётом фильтра по уровню и сортировки."""
    queryset = zone.reports.all()
    if risk_level:
        queryset = queryset.filter(risk_level=risk_level)

    order_field = (
        ordering if ordering in ALLOWED_ORDERINGS else DEFAULT_ORDERING
    )
    return queryset.order_by(order_field)


def get_zone_stats(zone):
    """Возвращает агрегаты по всем отчётам указанной зоны."""
    return zone.reports.aggregate(
        reports_count=Count('id'),
        avg_risk_index=Avg('risk_index'),
        max_risk_index=Max('risk_index'),
        max_magnitude=Max('max_magnitude'),
    )


def get_zones_with_stats():
    """Возвращает список зон с количеством отчётов и датой последнего."""
    return WatchZone.objects.annotate(
        reports_count=Count('reports'),
        last_report_at=Max('reports__created_at'),
    ).order_by('-created_at')
