"""Database entities (SQLAlchemy + GeoAlchemy2).

On startup, missing tables are created; existing tables and their data are used
as they are.
"""

from datetime import datetime
from enum import Enum

from geoalchemy2 import Geometry
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Double,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    TypeDecorator,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.ext.associationproxy import AssociationProxy, association_proxy
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import (
    PaymentMethod,
    PaymentStatus,
    RideRequestStatus,
    RideStatus,
    Role,
    TransactionMethod,
    TransactionType,
)


def _enum_by_name(enum_cls: type[Enum]) -> SAEnum:
    """Stored as its name in a varchar column."""
    return SAEnum(enum_cls, native_enum=False, length=255, validate_strings=True)


class OrdinalEnum(TypeDecorator):
    """Stored as its position (0, 1, ...) in a smallint column."""

    impl = SmallInteger
    cache_ok = True

    def __init__(self, enum_cls: type[Enum]):
        super().__init__()
        self.enum_cls = enum_cls
        self._members = list(enum_cls)

    def process_bind_param(self, value, dialect):
        return None if value is None else self._members.index(self.enum_cls(value))

    def process_result_value(self, value, dialect):
        return None if value is None else self._members[value]


def _point() -> Geometry:
    return Geometry(geometry_type="POINT", srid=4326)


def _id() -> Mapped[int]:
    return mapped_column(BigInteger, Identity(), primary_key=True)


class UserRole(Base):
    """One row per role of a user."""

    __tablename__ = "user_roles"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("app_user.id"), primary_key=True)
    role: Mapped[Role] = mapped_column("roles", _enum_by_name(Role), primary_key=True)


class User(Base):
    __tablename__ = "app_user"
    __table_args__ = (Index("idx_user_email", "email"),)

    id: Mapped[int] = _id()
    name: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password: Mapped[str | None] = mapped_column(String(255))

    role_entries: Mapped[set[UserRole]] = relationship(
        collection_class=set, cascade="all, delete-orphan", lazy="selectin"
    )
    # A set of Role values: user.roles.add(Role.DRIVER), Role.RIDER in user.roles
    roles: AssociationProxy[set[Role]] = association_proxy(
        "role_entries", "role", creator=lambda role: UserRole(role=role)
    )


class Rider(Base):
    __tablename__ = "rider"

    id: Mapped[int] = _id()
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("app_user.id"), unique=True)
    rating: Mapped[float | None] = mapped_column(Double)

    user: Mapped[User] = relationship(lazy="joined")


class Driver(Base):
    __tablename__ = "driver"
    __table_args__ = (Index("idx_driver_vehicle_id", "vehicle_id"),)

    id: Mapped[int] = _id()
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("app_user.id"), unique=True)
    is_available: Mapped[bool | None] = mapped_column(Boolean)
    rating: Mapped[float | None] = mapped_column(Double)
    vehicle_id: Mapped[str | None] = mapped_column(String(255))
    current_location = mapped_column(_point(), nullable=True)

    user: Mapped[User] = relationship(lazy="joined")


class RideRequest(Base):
    __tablename__ = "ride_request"

    id: Mapped[int] = _id()
    pickup_location = mapped_column(_point(), nullable=True)
    dropoff_location = mapped_column(_point(), nullable=True)
    requested_time: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)
    rider_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("rider.id"))
    payment_method: Mapped[PaymentMethod | None] = mapped_column(_enum_by_name(PaymentMethod))
    ride_request_status: Mapped[RideRequestStatus | None] = mapped_column(
        _enum_by_name(RideRequestStatus)
    )
    fare: Mapped[float | None] = mapped_column(Double)

    rider: Mapped[Rider] = relationship(lazy="joined")


class Ride(Base):
    __tablename__ = "ride"
    __table_args__ = (
        Index("id_ride_rider", "rider_id"),
        Index("id_ride_driver", "driver_id"),
    )

    id: Mapped[int] = _id()
    pickup_location = mapped_column(_point(), nullable=True)
    dropoff_location = mapped_column(_point(), nullable=True)
    created_time: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)
    drop_off_time: Mapped[datetime | None] = mapped_column(DateTime)
    rider_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("rider.id"))
    driver_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("driver.id"))
    payment_method: Mapped[PaymentMethod | None] = mapped_column(_enum_by_name(PaymentMethod))
    ride_status: Mapped[RideStatus | None] = mapped_column(_enum_by_name(RideStatus))
    otp: Mapped[str | None] = mapped_column(String(255))
    fare: Mapped[float | None] = mapped_column(Double)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime)

    rider: Mapped[Rider] = relationship(lazy="joined")
    driver: Mapped[Driver] = relationship(lazy="joined")


class Payment(Base):
    __tablename__ = "payment"

    id: Mapped[int] = _id()
    payment_method: Mapped[PaymentMethod | None] = mapped_column(_enum_by_name(PaymentMethod))
    ride_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ride.id"), unique=True)
    amount: Mapped[float | None] = mapped_column(Double)
    payment_status: Mapped[PaymentStatus | None] = mapped_column(_enum_by_name(PaymentStatus))
    # (sic) the column is spelled paymen_time in the database
    paymen_time: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)

    ride: Mapped[Ride] = relationship()


class Rating(Base):
    __tablename__ = "rating"
    __table_args__ = (
        Index("id_rating_rider", "rider_id"),
        Index("id_rating_driver", "driver_id"),
    )

    id: Mapped[int] = _id()
    ride_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ride.id"), unique=True)
    rider_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("rider.id"))
    driver_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("driver.id"))
    driver_rating: Mapped[int | None] = mapped_column(Integer)
    rider_rating: Mapped[int | None] = mapped_column(Integer)


class UserSession(Base):
    """A refresh-token session."""

    __tablename__ = "session"

    id: Mapped[int] = _id()
    refresh_token: Mapped[str | None] = mapped_column(String(255))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("app_user.id"))


class Wallet(Base):
    __tablename__ = "wallet"

    id: Mapped[int] = _id()
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("app_user.id"), unique=True, nullable=False
    )
    balance: Mapped[float | None] = mapped_column(Double, default=0.0)

    user: Mapped[User] = relationship(lazy="joined")
    transactions: Mapped[list["WalletTransaction"]] = relationship(
        back_populates="wallet", order_by="WalletTransaction.id"
    )


class WalletTransaction(Base):
    __tablename__ = "wallet_transaction"

    id: Mapped[int] = _id()
    # (sic) spelled "amout" in the database and in the JSON the frontend reads
    amout: Mapped[float | None] = mapped_column(Double)
    transaction_type: Mapped[TransactionType | None] = mapped_column(OrdinalEnum(TransactionType))
    transaction_method: Mapped[TransactionMethod | None] = mapped_column(
        OrdinalEnum(TransactionMethod)
    )
    ride_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ride.id"))
    wallet_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("wallet.id"))
    time_stamp: Mapped[datetime | None] = mapped_column(DateTime, default=datetime.now)

    ride: Mapped[Ride | None] = relationship()
    wallet: Mapped[Wallet] = relationship(back_populates="transactions")
