"""Ride fare strategies: normal pricing, and surge pricing in the evening rush."""

from collections.abc import Sequence
from datetime import datetime, time
from typing import Protocol

from app.strategies import distance

RIDE_FARE_MULTIPLIER = 10  # per km
SURGE_FACTOR = 2
SURGE_START = time(18, 0)
SURGE_END = time(21, 0)


class RideFareCalculationStrategy(Protocol):
    def calculate_fare(self, pickup: Sequence[float], dropoff: Sequence[float]) -> float: ...


class DefaultFareCalculationStrategy:
    def calculate_fare(self, pickup: Sequence[float], dropoff: Sequence[float]) -> float:
        return distance.calculate_distance_km(pickup, dropoff) * RIDE_FARE_MULTIPLIER


class SurgePricingFareCalculationStrategy:
    def calculate_fare(self, pickup: Sequence[float], dropoff: Sequence[float]) -> float:
        return distance.calculate_distance_km(pickup, dropoff) * RIDE_FARE_MULTIPLIER * SURGE_FACTOR


_default = DefaultFareCalculationStrategy()
_surge = SurgePricingFareCalculationStrategy()


def ride_fare_calculation_strategy(now: datetime | None = None) -> RideFareCalculationStrategy:
    current = (now or datetime.now()).time()
    return _surge if SURGE_START < current < SURGE_END else _default
