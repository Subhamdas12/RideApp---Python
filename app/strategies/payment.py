"""How a finished ride is paid for, per payment method."""

from typing import Protocol

from sqlalchemy.orm import Session

from app.enums import PaymentMethod, PaymentStatus, TransactionMethod
from app.models import Payment
from app.services import wallet as wallet_service

PLATFORM_COMMISSION = 0.3


class PaymentStrategy(Protocol):
    def process_payment(self, db: Session, payment: Payment) -> None: ...


class CashPaymentStrategy:
    """The rider pays the driver in cash; the platform's commission comes out of the driver's wallet."""

    def process_payment(self, db: Session, payment: Payment) -> None:
        ride = payment.ride
        commission = payment.amount * PLATFORM_COMMISSION
        wallet_service.deduct_money_from_wallet(
            db, ride.driver.user, commission, ride, TransactionMethod.RIDE
        )
        payment.payment_status = PaymentStatus.CONFIRMED


class WalletPaymentStrategy:
    """The fare moves from the rider's wallet to the driver's, minus the platform's commission."""

    def process_payment(self, db: Session, payment: Payment) -> None:
        ride = payment.ride
        wallet_service.deduct_money_from_wallet(
            db, ride.rider.user, payment.amount, ride, TransactionMethod.RIDE
        )
        driver_cut = payment.amount * (1 - PLATFORM_COMMISSION)
        wallet_service.add_money_to_wallet(db, ride.driver.user, driver_cut, ride, TransactionMethod.RIDE)
        payment.payment_status = PaymentStatus.CONFIRMED


_strategies: dict[PaymentMethod, PaymentStrategy] = {
    PaymentMethod.CASH: CashPaymentStrategy(),
    PaymentMethod.WALLET: WalletPaymentStrategy(),
}


def payment_strategy(payment_method: PaymentMethod) -> PaymentStrategy:
    return _strategies[payment_method]
