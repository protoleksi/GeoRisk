import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import requests

USGS_API_URL = 'https://earthquake.usgs.gov/fdsnws/event/1/query'
REQUEST_TIMEOUT = 10
DEFAULT_LIMIT = 500
MAX_PLACE_LENGTH = 255


class USGSClientError(Exception):
    """Ошибка при получении или разборе данных USGS API."""


@dataclass(frozen=True)
class EarthquakeDTO:
    external_id: str
    magnitude: float
    depth_km: float
    latitude: float
    longitude: float
    occurred_at: datetime
    place: str


def is_valid_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def parse_timestamp(value):
    if not is_valid_number(value):
        return None
    try:
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def parse_feature(feature):
    if not isinstance(feature, dict):
        return None

    external_id = feature.get('id')
    if not isinstance(external_id, str) or not external_id.strip():
        return None

    properties = feature.get('properties')
    geometry = feature.get('geometry')
    if not isinstance(properties, dict) or not isinstance(geometry, dict):
        return None

    coordinates = geometry.get('coordinates')
    if not isinstance(coordinates, list) or len(coordinates) < 3:
        return None

    longitude, latitude, depth_km = coordinates[:3]
    magnitude = properties.get('mag')
    raw_time = properties.get('time')

    if not all(
        is_valid_number(value)
        for value in (magnitude, depth_km, longitude, latitude)
    ):
        return None

    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        return None

    occurred_at = parse_timestamp(raw_time)
    if occurred_at is None:
        return None

    raw_place = properties.get('place')
    place = raw_place[:MAX_PLACE_LENGTH] if isinstance(raw_place, str) else ''

    return EarthquakeDTO(
        external_id=external_id.strip(),
        magnitude=float(magnitude),
        depth_km=float(depth_km),
        latitude=float(latitude),
        longitude=float(longitude),
        occurred_at=occurred_at,
        place=place,
    )


def build_params(latitude, longitude, radius_km, days_back, min_magnitude):
    starttime = (
        datetime.now(timezone.utc) - timedelta(days=days_back)
    ).replace(microsecond=0)
    return {
        'format': 'geojson',
        'latitude': latitude,
        'longitude': longitude,
        'maxradiuskm': radius_km,
        'starttime': starttime.isoformat(),
        'minmagnitude': min_magnitude,
        'limit': DEFAULT_LIMIT,
    }


def request_payload(params):
    """Выполняет HTTP-запрос к USGS API и возвращает JSON или None (204)."""
    try:
        response = requests.get(
            USGS_API_URL,
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.Timeout as exc:
        raise USGSClientError(
            'Превышено время ожидания ответа от USGS API.'
        ) from exc
    except requests.ConnectionError as exc:
        raise USGSClientError(
            'Не удалось подключиться к USGS API.'
        ) from exc
    except requests.RequestException as exc:
        raise USGSClientError(
            f'Ошибка сетевого запроса к USGS API: {exc}'
        ) from exc

    if response.status_code == 204:
        return None

    if 400 <= response.status_code < 600:
        raise USGSClientError(
            f'USGS API вернул ошибку HTTP {response.status_code}.'
        )

    try:
        return response.json()
    except ValueError as exc:
        raise USGSClientError(
            'USGS API вернул некорректный JSON.'
        ) from exc


def parse_features(payload):
    """Проверяет структуру GeoJSON и разбирает список событий."""
    if not isinstance(payload, dict):
        raise USGSClientError(
            'Неожиданный формат ответа USGS API: ожидался объект.'
        )

    features = payload.get('features')
    if not isinstance(features, list):
        raise USGSClientError(
            'Неожиданный формат ответа USGS API: поле features не список.'
        )

    events = []
    for feature in features:
        dto = parse_feature(feature)
        if dto is not None:
            events.append(dto)
    return events


def fetch_earthquakes(
    latitude,
    longitude,
    radius_km,
    days_back,
    min_magnitude,
) -> list[EarthquakeDTO]:
    """Запрашивает события USGS и возвращает список валидных DTO."""
    params = build_params(
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
        days_back=days_back,
        min_magnitude=min_magnitude,
    )
    payload = request_payload(params)
    if payload is None:
        return []
    return parse_features(payload)
