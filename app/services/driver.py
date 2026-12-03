from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import RideRequestStatus, RideStatus
from app.exceptions import ResourceNotFoundException, RuntimeConflictException
from app.geometry import to_point
from app.models import Driver, Ride, User
from app.schemas import DriverDTO, Page, RideDTO, RiderDTO
from app.services import payment as payment_service
from app.services import rating as rating_service
from app.services import ride as ride_service
from app.services import user as user_service
from app.websocket.broker import broker


def get_current_driver(db: Session, user: User, *, for_update: bool = False) -> Driver:
    stmt = select(Driver).where(Driver.user_id == user.id)
    if for_update:
        stmt = stmt.with_for_update(of=Driver).execution_options(populate_existing=True)
    driver = db.scalars(stmt).first()
    if driver is None:
        raise ResourceNotFoundException(f"No driver is associated with user with id {user.id}")
    return driver


def update_driver_availability(driver: Driver, available: bool) -> Driver:
    driver.is_available = available
    return driver


def _accepted_ride(db: Session, user: User, ride_id: int, action: str) -> tuple[Driver, Ride]:
    """The ride, locked, after checking the current driver is the one who accepted it."""
    ride = ride_service.get_ride_by_id(db, ride_id, for_update=True)
    driver = get_current_driver(db, user)
    if ride.driver_id != driver.id:
        raise RuntimeConflictException(f"Driver cannot {action} the ride as they have not accepted it")
    return driver, ride


def accept_ride(db: Session, user: User, ride_request_id: int) -> RideDTO:
    ride_request = ride_service.find_ride_request_by_id(db, ride_request_id, for_update=True)
    if ride_request.ride_request_status != RideRequestStatus.PENDING:
        raise RuntimeConflictException(
            f"Ride request cannot be accepted, status is {ride_request.ride_request_status}"
        )

    driver = get_current_driver(db, user, for_update=True)
    if not driver.is_available:
        raise RuntimeConflictException("Driver cannot accept the ride due to unavailability")

    update_driver_availability(driver, False)
    ride = ride_service.create_new_ride(db, ride_request, driver)
    db.commit()

    ride_dto = RideDTO.model_validate(ride)
    broker.publish(f"/topic/rider/rideAccepted/{ride.rider.user_id}", ride_dto)
    return ride_dto


def start_ride(db: Session, user: User, ride_id: int, otp: str) -> RideDTO:
    _, ride = _accepted_ride(db, user, ride_id, "start")
    if ride.ride_status != RideStatus.CONFIRMED:
        raise RuntimeConflictException(
            f"Ride status is not CONFIRMED, hence cannot be started, status: {ride.ride_status}"
        )
    if otp != ride.otp:
        raise RuntimeConflictException("OTP is not valid")

    ride.started_at = datetime.now()
    ride.ride_status = RideStatus.ONGOING
    payment_service.create_new_payment(db, ride)
    rating_service.create_new_rating(db, ride)
    db.commit()

    ride_dto = RideDTO.model_validate(ride)
    broker.publish(f"/topic/rider/rideStart/{ride.rider.user_id}", ride_dto)
    return ride_dto


def end_ride(db: Session, user: User, ride_id: int) -> RideDTO:
    driver, ride = _accepted_ride(db, user, ride_id, "end")
    if ride.ride_status != RideStatus.ONGOING:
        raise RuntimeConflictException(
            f"Ride status is not ONGOING, hence cannot be ended, status: {ride.ride_status}"
        )

    ride.ended_at = datetime.now()
    ride.ride_status = RideStatus.ENDED
    update_driver_availability(driver, True)
    payment_service.process_payment(db, ride)
    db.commit()

    ride_dto = RideDTO.model_validate(ride)
    broker.publish(f"/topic/rider/rideEnd/{ride.rider.user_id}", ride_dto)
    return ride_dto


def cancel_ride(db: Session, user: User, ride_id: int) -> RideDTO:
    driver, ride = _accepted_ride(db, user, ride_id, "cancel")
    if ride.ride_status != RideStatus.CONFIRMED:
        raise RuntimeConflictException(
            f"Ride status is not CONFIRMED, hence cannot be cancelled, status: {ride.ride_status}"
        )

    ride.ride_status = RideStatus.CANCELLED
    update_driver_availability(driver, True)
    db.commit()

    ride_dto = RideDTO.model_validate(ride)
    broker.publish(f"/topic/rider/rideCancel/{ride.rider.user_id}", ride_dto)
    return ride_dto


def rate_rider(db: Session, user: User, ride_id: int, rating: int) -> RiderDTO:
    ride = ride_service.get_ride_by_id(db, ride_id)
    driver = get_current_driver(db, user)
    if ride.driver_id != driver.id:
        raise RuntimeConflictException("Driver is not the owner of this ride")
    if ride.ride_status != RideStatus.ENDED:
        raise RuntimeConflictException(
            f"Ride status is not ENDED, hence cannot start rating, status: {ride.ride_status}"
        )
    return rating_service.rate_rider(db, ride, rating)


def get_my_profile(db: Session, user: User) -> DriverDTO:
    return DriverDTO.model_validate(get_current_driver(db, user))


def get_all_my_rides(db: Session, user: User, page: int, size: int) -> Page[RideDTO]:
    driver = get_current_driver(db, user)
    return ride_service.get_rides_page(db, Ride.driver_id == driver.id, page, size)


def set_driver_availability(db: Session, user: User, is_available: bool) -> DriverDTO:
    driver = update_driver_availability(get_current_driver(db, user), is_available)
    db.commit()
    return DriverDTO.model_validate(driver)


def set_driver_location(db: Session, user_id: int, coordinates: Sequence[float]) -> DriverDTO:
    user = user_service.get_user_by_id(db, user_id)
    driver = db.scalars(select(Driver).where(Driver.user_id == user.id)).first()
    if driver is None:
        raise ResourceNotFoundException(f"No driver found with userId {user_id}")
    driver.current_location = to_point(coordinates)
    db.commit()
    return DriverDTO.model_validate(driver)
