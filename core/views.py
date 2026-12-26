from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from core.forms import WatchZoneForm
from core.models import RiskReport, WatchZone
from core.services.risk_calculator import RiskCalculator
from core.services.zone_analysis import analyze_zone

PARTIAL_DATA_WARNING = (
    'Данные USGS недоступны, расчёт выполнен по сохранённым событиям.'
)


def zone_form(request, pk=None):
    """Создаёт или редактирует геозону и запускает расчёт риска."""
    zone = get_object_or_404(WatchZone, pk=pk) if pk is not None else None

    if request.method == 'POST':
        form = WatchZoneForm(request.POST, instance=zone)
        if form.is_valid():
            saved_zone = form.save()
            report = analyze_zone(saved_zone)
            if report.is_partial_data:
                messages.warning(request, PARTIAL_DATA_WARNING)
            return redirect('core:report_detail', pk=report.pk)
    else:
        form = WatchZoneForm(instance=zone)

    return render(
        request,
        'core/zone_form.html',
        {'form': form, 'zone': zone},
    )


def report_detail(request, pk):
    """Отображает сохранённый отчёт о сейсмическом риске."""
    report = get_object_or_404(
        RiskReport.objects.select_related('zone'),
        pk=pk,
    )
    level_label = RiskCalculator.LEVEL_LABELS.get(
        report.risk_level,
        report.risk_level,
    )
    report_events = report.report_events.select_related(
        'earthquake'
    ).order_by('distance_km')

    return render(
        request,
        'core/report_detail.html',
        {
            'report': report,
            'level_label': level_label,
            'report_events': report_events,
        },
    )
