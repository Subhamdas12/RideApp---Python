"""Which available drivers get a new ride request.

Distances are computed on `geography`, so they are in metres.
"""

from collections.abc import Sequence
from typing import Protocol

from geoalchemy2 import Geography
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session

from app.models import Driver

MAX_DRIVERS = 10


def _geography(longitude: float, latitude: float):
    return cast(func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326), Geography)


def _driver_location():
    return cast(Driver.current_location, Geography)


class DriverMatchingStrategy(Protocol):
    def find_matching_drivers(self, db: Session, pickup: Sequence[float]) -> list[Driver]: ...


class NearestDriverStrategy:
    """Up to 10 available drivers within 10 km, nearest first."""

    RADIUS_METRES = 10_000

    def find_matching_drivers(self, db: Session, pickup: Sequence[float]) -> list[Driver]:
        point = _geography(*pickup)
        stmt = (
            select(Driver)
            .where(
                Driver.is_available.is_(True),
                func.ST_DWithin(_driver_location(), point, self.RADIUS_METRES),
            )
            .order_by(func.ST_Distance(_driver_location(), point))
            .limit(MAX_DRIVERS)
        )
        return list(db.scalars(stmt))


class HighestRatedDriverStrategy:
    """Up to 10 available drivers within 15 km, best rated first."""

    RADIUS_METRES = 15_000

    def find_matching_drivers(self, db: Session, pickup: Sequence[float]) -> list[Driver]:
        stmt = (
            select(Driver)
            .where(
                Driver.is_available.is_(True),
                func.ST_DWithin(_driver_location(), _geography(*pickup), self.RADIUS_METRES),
            )
            .order_by(Driver.rating.desc().nulls_last())
            .limit(MAX_DRIVERS)
        )
        return list(db.scalars(stmt))


_nearest = NearestDriverStrategy()
_highest_rated = HighestRatedDriverStrategy()


def driver_matching_strategy(rider_rating: float | None) -> DriverMatchingStrategy:
    return _highest_rated if (rider_rating or 0.0) >= 4.5 else _nearest
