import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enums import RideRequestStatus, RideStatus
from app.exceptions import ResourceNotFoundException
from app.models import Driver, Ride, RideRequest
from app.schemas import Page, RideDTO


def find_ride_request_by_id(db: Session, ride_request_id: int, *, for_update: bool = False) -> RideRequest:
    stmt = select(RideRequest).where(RideRequest.id == ride_request_id)
    if for_update:
        # Lock the request so a driver accepting and the rider cancelling can't both win
        stmt = stmt.with_for_update(of=RideRequest).execution_options(populate_existing=True)
    ride_request = db.scalars(stmt).first()
    if ride_request is None:
        raise ResourceNotFoundException(f"Ride request not found with id {ride_request_id}")
    return ride_request


def create_new_ride(db: Session, ride_request: RideRequest, driver: Driver) -> Ride:
    ride_request.ride_request_status = RideRequestStatus.CONFIRMED
    ride = Ride(
        pickup_location=ride_request.pickup_location,
        dropoff_location=ride_request.dropoff_location,
        rider=ride_request.rider,
        payment_method=ride_request.payment_method,
        fare=ride_request.fare,
        ride_status=RideStatus.CONFIRMED,
        driver=driver,
        otp=_generate_random_otp(),
    )
    db.add(ride)
    return ride


def _generate_random_otp() -> str:
    return f"{secrets.randbelow(10000):04d}"


def get_ride_by_id(db: Session, ride_id: int, *, for_update: bool = False) -> Ride:
    stmt = select(Ride).where(Ride.id == ride_id)
    if for_update:
        # Lock the ride so two status changes (e.g. end and cancel) can't both go through
        stmt = stmt.with_for_update(of=Ride).execution_options(populate_existing=True)
    ride = db.scalars(stmt).first()
    if ride is None:
        raise ResourceNotFoundException(f"Ride not found with id {ride_id}")
    return ride


def get_rides_page(db: Session, condition, page: int, size: int) -> Page[RideDTO]:
    """Rides matching condition, newest first."""
    total = db.scalar(select(func.count()).select_from(Ride).where(condition)) or 0
    rides = db.scalars(
        select(Ride)
        .where(condition)
        .order_by(Ride.created_time.desc(), Ride.id.desc())
        .offset(page * size)
        .limit(size)
    ).all()
    return Page[RideDTO].of([RideDTO.model_validate(ride) for ride in rides], page, size, total)
