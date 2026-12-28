from math import asin, cos, radians, sin, sqrt
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.emergency import Hospital, HospitalService


def haversine_km(latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float) -> float:
    radius_km = 6371.0
    lat_a, lat_b = radians(latitude_a), radians(latitude_b)
    delta_lat = radians(latitude_b - latitude_a)
    delta_lon = radians(longitude_b - longitude_a)
    value = (
        sin(delta_lat / 2) ** 2
        + cos(lat_a) * cos(lat_b) * sin(delta_lon / 2) ** 2
    )
    return radius_km * 2 * asin(sqrt(value))


def rank_matching_hospitals(
    db: Session,
    latitude: float,
    longitude: float,
    required_service: str,
    limit: int = 10,
) -> list[tuple[Hospital, float, list[str]]]:
    hospitals = db.scalars(
        select(Hospital).where(Hospital.is_active == True)
    ).all()
    ranked: list[tuple[Hospital, float, list[str]]] = []
    required = required_service.casefold()
    for hospital in hospitals:
        matched = [
            service.service_name
            for service in hospital.services
            if required in service.service_name.casefold()
        ]
        if not matched:
            continue
        distance = haversine_km(
            latitude,
            longitude,
            hospital.latitude,
            hospital.longitude,
        )
        ranked.append((hospital, round(distance, 3), matched))
    ranked.sort(key=lambda item: item[1])
    return ranked[:limit]
