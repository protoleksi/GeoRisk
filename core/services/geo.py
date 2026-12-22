import math

from django.db.models import Q

EARTH_RADIUS_KM = 6371.0
MIN_LATITUDE = -90.0
MAX_LATITUDE = 90.0
MIN_LONGITUDE = -180.0
MAX_LONGITUDE = 180.0
HALF_LONGITUDE_SPAN = 180.0
FULL_LONGITUDE_SPAN = 360.0


def haversine_km(lat1, lon1, lat2, lon2):
    """Возвращает расстояние между двумя точками на сфере в километрах."""
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    sin_half_lat = math.sin(delta_lat / 2)
    sin_half_lon = math.sin(delta_lon / 2)
    haversine_value = (
        sin_half_lat ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * sin_half_lon ** 2
    )
    clamped_value = min(1.0, max(0.0, haversine_value))
    central_angle = 2 * math.asin(math.sqrt(clamped_value))
    return EARTH_RADIUS_KM * central_angle


def normalize_longitude(longitude):
    """Приводит долготу к диапазону [-180, 180)."""
    return (
        (longitude + HALF_LONGITUDE_SPAN) % FULL_LONGITUDE_SPAN
        - HALF_LONGITUDE_SPAN
    )


def build_bounding_box_filter(latitude, longitude, radius_km):
    """Строит Q-фильтр прямоугольника вокруг точки с учётом полюсов и ±180°."""
    delta_lat = math.degrees(radius_km / EARTH_RADIUS_KM)
    lat_min = max(MIN_LATITUDE, latitude - delta_lat)
    lat_max = min(MAX_LATITUDE, latitude + delta_lat)
    lat_filter = Q(latitude__range=(lat_min, lat_max))

    poleward_lat = abs(latitude) + delta_lat
    if poleward_lat >= MAX_LATITUDE:
        return lat_filter

    # Берём широту ближе к полюсу, чтобы не потерять события на краю круга.
    cos_lat = math.cos(math.radians(poleward_lat))
    delta_lon = delta_lat / cos_lat
    if delta_lon >= HALF_LONGITUDE_SPAN:
        return lat_filter

    lon_min = longitude - delta_lon
    lon_max = longitude + delta_lon

    if lon_min < MIN_LONGITUDE or lon_max > MAX_LONGITUDE:
        normalized_min = normalize_longitude(lon_min)
        normalized_max = normalize_longitude(lon_max)
        lon_filter = (
            Q(longitude__gte=normalized_min)
            | Q(longitude__lte=normalized_max)
        )
        return lat_filter & lon_filter

    return lat_filter & Q(longitude__range=(lon_min, lon_max))
