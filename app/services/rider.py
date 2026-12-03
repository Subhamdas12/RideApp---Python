from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import PaymentMethod, RideRequestStatus, RideStatus
from app.exceptions import BadRequestException, ResourceNotFoundException, RuntimeConflictException
from app.geometry import to_point
from app.models import Ride, RideRequest, Rider, User
from app.schemas import DriverDTO, Page, RideDTO, RideRequestBody, RideRequestDTO, RiderDTO
from app.services import driver as driver_service
from app.services import rating as rating_service
from app.services import ride as ride_service
from app.services import wallet as wallet_service
from app.strategies.driver_matching import driver_matching_strategy
from app.strategies.fare import ride_fare_calculation_strategy
from app.websocket.broker import broker


def create_new_rider(db: Session, user: User) -> Rider:
    rider = Rider(user=user, rating=0.0)
    db.add(rider)
    return rider


def get_current_rider(db: Session, user: User) -> Rider:
    rider = db.scalars(select(Rider).where(Rider.user_id == user.id)).first()
    if rider is None:
        raise ResourceNotFoundException(f"Rider not associated with user id : {user.id}")
    return rider


def request_ride(db: Session, user: User, body: RideRequestBody) -> RideRequestDTO:
    rider = get_current_rider(db, user)
    if body.payment_method is None:
        raise BadRequestException("Payment method is required")

    pickup = body.pickup_location.coordinates
    dropoff = body.dropoff_location.coordinates
    fare = ride_fare_calculation_strategy().calculate_fare(pickup, dropoff)

    # Wallet rides are charged when the trip ends, so the balance must cover the fare up front
    if body.payment_method is PaymentMethod.WALLET:
        balance = wallet_service.find_by_user(db, user).balance or 0.0
        if balance < fare:
            raise RuntimeConflictException(
                f"Insufficient wallet balance: ₹{balance:.2f} available, "
                f"₹{fare:.2f} needed for this ride. Please choose cash."
            )

    ride_request = RideRequest(
        pickup_location=to_point(pickup),
        dropoff_location=to_point(dropoff),
        rider=rider,
        payment_method=body.payment_method,
        ride_request_status=RideRequestStatus.PENDING,
        fare=fare,
    )
    db.add(ride_request)
    db.commit()

    ride_request_dto = RideRequestDTO.model_validate(ride_request)
    for driver in driver_matching_strategy(rider.rating).find_matching_drivers(db, pickup):
        broker.publish(f"/topic/driver/requestRide/{driver.user_id}", ride_request_dto)
    return ride_request_dto


def cancel_ride(db: Session, user: User, ride_id: int) -> RideDTO:
    rider = get_current_rider(db, user)
    ride = ride_service.get_ride_by_id(db, ride_id, for_update=True)
    if ride.rider_id != rider.id:
        raise RuntimeConflictException(f"Rider does not own the ride with id {ride_id}")
    if ride.ride_status != RideStatus.CONFIRMED:
        raise RuntimeConflictException(f"Ride cannot be cancelled, invalid status: {ride.ride_status}")

    ride.ride_status = RideStatus.CANCELLED
    driver_service.update_driver_availability(ride.driver, True)
    db.commit()

    ride_dto = RideDTO.model_validate(ride)
    # Tell the driver, so their screen doesn't stay on "pick up rider"
    broker.publish(f"/topic/driver/rideCancel/{ride.driver.user_id}", ride_dto)
    return ride_dto


def cancel_ride_request(db: Session, user: User, ride_request_id: int) -> RideRequestDTO:
    """Cancel a request that no driver has accepted yet."""
    rider = get_current_rider(db, user)
    ride_request = ride_service.find_ride_request_by_id(db, ride_request_id, for_update=True)
    if ride_request.rider_id != rider.id:
        raise RuntimeConflictException(f"Rider does not own the ride request with id {ride_request_id}")
    if ride_request.ride_request_status != RideRequestStatus.PENDING:
        raise RuntimeConflictException(
            f"Ride request cannot be cancelled, status: {ride_request.ride_request_status}"
        )

    ride_request.ride_request_status = RideRequestStatus.CANCELLED
    db.commit()

    # The request went to several drivers; let them all drop it from their list
    broker.publish("/topic/driver/rideRequestCancelled", {"rideRequestId": ride_request.id})
    return RideRequestDTO.model_validate(ride_request)


def rate_driver(db: Session, user: User, ride_id: int, rating: int) -> DriverDTO:
    ride = ride_service.get_ride_by_id(db, ride_id)
    rider = get_current_rider(db, user)
    if ride.rider_id != rider.id:
        raise RuntimeConflictException("Rider is not the owner of the ride")
    if ride.ride_status != RideStatus.ENDED:
        raise RuntimeConflictException(
            f"Ride status is not ENDED, hence cannot start rating, status: {ride.ride_status}"
        )
    return rating_service.rate_driver(db, ride, rating)


def get_my_profile(db: Session, user: User) -> RiderDTO:
    return RiderDTO.model_validate(get_current_rider(db, user))


def get_all_my_rides(db: Session, user: User, page: int, size: int) -> Page[RideDTO]:
    rider = get_current_rider(db, user)
    return ride_service.get_rides_page(db, Ride.rider_id == rider.id, page, size)


def get_pricing(body: RideRequestBody) -> float:
    return ride_fare_calculation_strategy().calculate_fare(
        body.pickup_location.coordinates, body.dropoff_location.coordinates
    )
