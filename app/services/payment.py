from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import PaymentStatus
from app.exceptions import ResourceNotFoundException
from app.models import Payment, Ride
from app.strategies.payment import payment_strategy


def create_new_payment(db: Session, ride: Ride) -> Payment:
    payment = Payment(
        ride=ride,
        payment_method=ride.payment_method,
        amount=ride.fare,
        payment_status=PaymentStatus.PENDING,
    )
    db.add(payment)
    return payment


def process_payment(db: Session, ride: Ride) -> None:
    payment = db.scalars(select(Payment).where(Payment.ride_id == ride.id)).first()
    if payment is None:
        raise ResourceNotFoundException(f"Payment not found for ride with id: {ride.id}")
    payment_strategy(payment.payment_method).process_payment(db, payment)
