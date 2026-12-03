from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import TransactionMethod, TransactionType
from app.exceptions import ResourceNotFoundException
from app.models import Ride, User, Wallet, WalletTransaction
from app.schemas import WalletDTO


def create_new_wallet(db: Session, user: User) -> Wallet:
    wallet = Wallet(user=user, balance=0.0)
    db.add(wallet)
    return wallet


def find_by_user(db: Session, user: User, *, for_update: bool = False) -> Wallet:
    stmt = select(Wallet).where(Wallet.user_id == user.id)
    if for_update:
        # Lock the row and re-read it, so concurrent payments can't lose an update
        stmt = stmt.with_for_update(of=Wallet).execution_options(populate_existing=True)
    wallet = db.scalars(stmt).first()
    if wallet is None:
        raise ResourceNotFoundException(f"No wallet found with user with id {user.id}")
    return wallet


def _record(
    db: Session,
    user: User,
    amount: float,
    transaction_type: TransactionType,
    ride: Ride | None,
    transaction_method: TransactionMethod,
) -> Wallet:
    wallet = find_by_user(db, user, for_update=True)
    signed_amount = amount if transaction_type is TransactionType.CREDIT else -amount
    wallet.balance = (wallet.balance or 0.0) + signed_amount
    db.add(
        WalletTransaction(
            amout=amount,
            transaction_type=transaction_type,
            transaction_method=transaction_method,
            ride=ride,
            wallet=wallet,
        )
    )
    return wallet


def add_money_to_wallet(
    db: Session, user: User, amount: float, ride: Ride | None, transaction_method: TransactionMethod
) -> Wallet:
    return _record(db, user, amount, TransactionType.CREDIT, ride, transaction_method)


def deduct_money_from_wallet(
    db: Session, user: User, amount: float, ride: Ride | None, transaction_method: TransactionMethod
) -> Wallet:
    return _record(db, user, amount, TransactionType.DEBIT, ride, transaction_method)


def get_my_wallet(db: Session, user: User) -> WalletDTO:
    return WalletDTO.model_validate(find_by_user(db, user))


def add_value_to_my_wallet(db: Session, user: User, amount: float) -> WalletDTO:
    """Test-only top-up: adds money with no real payment behind it."""
    wallet = add_money_to_wallet(db, user, amount, None, TransactionMethod.BANKING)
    db.commit()
    return WalletDTO.model_validate(wallet)
