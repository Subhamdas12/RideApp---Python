from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import RuntimeConflictException
from app.models import Rating, Ride
from app.schemas import DriverDTO, RiderDTO


def create_new_rating(db: Session, ride: Ride) -> Rating:
    rating = Rating(ride_id=ride.id, rider_id=ride.rider_id, driver_id=ride.driver_id)
    db.add(rating)
    return rating


def _rating_for(db: Session, ride: Ride) -> Rating:
    rating = db.scalars(select(Rating).where(Rating.ride_id == ride.id)).first()
    # Older rides may have no rating row yet: create it on first use
    return rating or create_new_rating(db, ride)


def _average(db: Session, column, condition) -> float:
    """Average of the ratings given so far; rides not rated yet don't count."""
    average = db.scalar(select(func.avg(column)).where(condition))
    return float(average) if average is not None else 0.0


def rate_rider(db: Session, ride: Ride, rating_value: int) -> RiderDTO:
    rating = _rating_for(db, ride)
    if rating.rider_rating is not None:
        raise RuntimeConflictException("Rider is already rated, cannot rate again")
    rating.rider_rating = rating_value
    db.flush()

    rider = ride.rider
    rider.rating = _average(db, Rating.rider_rating, Rating.rider_id == rider.id)
    db.commit()
    return RiderDTO.model_validate(rider)


def rate_driver(db: Session, ride: Ride, rating_value: int) -> DriverDTO:
    rating = _rating_for(db, ride)
    if rating.driver_rating is not None:
        raise RuntimeConflictException("Driver is already rated, cannot rate again")
    rating.driver_rating = rating_value
    db.flush()

    driver = ride.driver
    driver.rating = _average(db, Rating.driver_rating, Rating.driver_id == driver.id)
    db.commit()
    return DriverDTO.model_validate(driver)
