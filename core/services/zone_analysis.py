from core.models import RiskReport
from core.services.importer import import_earthquakes
from core.services.risk_calculator import RiskCalculator
from core.services.usgs_client import USGSClientError, fetch_earthquakes


def analyze_zone(zone) -> RiskReport:
    """Загружает события USGS и рассчитывает отчёт о риске для зоны."""
    is_partial_data = False
    try:
        events = fetch_earthquakes(
            latitude=zone.latitude,
            longitude=zone.longitude,
            radius_km=zone.radius_km,
            days_back=zone.days_back,
            min_magnitude=zone.min_magnitude,
        )
        import_earthquakes(events)
    except USGSClientError:
        is_partial_data = True

    return RiskCalculator().calculate(
        zone,
        is_partial_data=is_partial_data,
    )
