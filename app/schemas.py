"""Request and response DTOs.

Python fields are snake_case; JSON uses camelCase, the names the frontend expects.
"""

import math
import re
from datetime import datetime
from typing import Annotated, Any, Generic, TypeVar

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel
from pydantic_core import PydanticCustomError

from app.enums import (
    PaymentMethod,
    RideRequestStatus,
    RideStatus,
    Role,
    TransactionMethod,
    TransactionType,
)
from app.geometry import point_coordinates

T = TypeVar("T")


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        serialize_by_alias=True,
        from_attributes=True,
        allow_inf_nan=False,
    )


def invalid(message: str) -> PydanticCustomError:
    """A validation error whose message is shown to the client as is."""
    return PydanticCustomError("invalid", message)


def checked():
    """Default for an optional-looking field whose validator reports it as required."""
    return Field(default=None, validate_default=True)


def _required(value: str | None, message: str) -> str:
    if value is None or not value.strip():
        raise invalid(message)
    return value


def _check_name(value: str | None) -> str:
    value = _required(value, "Name is required")
    if not 2 <= len(value) <= 50:
        raise invalid("Name must be between 2 and 50 characters")
    return value


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+$")


def _check_email(value: str | None) -> str:
    value = _required(value, "Email is required")
    if not _EMAIL.match(value):
        raise invalid("Email should be valid")
    return value


def _check_password(value: str | None) -> str:
    value = _required(value, "Password is required")
    if len(value) < 6:
        raise invalid("Password must be at least 6 characters long")
    return value


def _check_coordinates(value: list[float]) -> list[float]:
    if len(value) != 2:
        raise invalid("Coordinates must be [longitude, latitude]")
    longitude, latitude = value
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise invalid("Coordinates are out of range")
    return value


Name = Annotated[str | None, AfterValidator(_check_name)]
Email = Annotated[str | None, AfterValidator(_check_email)]
Password = Annotated[str | None, AfterValidator(_check_password)]
Coordinates = Annotated[list[float], AfterValidator(_check_coordinates)]  # [longitude, latitude]


# ---------------------------------------------------------------- geometry

class PointDTO(CamelModel):
    coordinates: Coordinates
    type: str = "Point"


def _point_from_entity(value: Any) -> Any:
    if value is None or isinstance(value, (dict, PointDTO)):
        return value
    return {"coordinates": point_coordinates(value), "type": "Point"}


Point = Annotated[PointDTO | None, BeforeValidator(_point_from_entity)]


# ---------------------------------------------------------------- users

class UserDTO(CamelModel):
    id: int
    name: str | None = None
    email: str
    roles: list[Role] = []

    @field_validator("roles", mode="before")
    @classmethod
    def sort_roles(cls, value: Any) -> list:
        return sorted(value or [])


class RiderDTO(CamelModel):
    id: int
    user: UserDTO
    rating: float | None = None


class DriverDTO(CamelModel):
    id: int
    user: UserDTO
    is_available: bool | None = None
    rating: float | None = None
    vehicle_id: str | None = None


# ---------------------------------------------------------------- auth

class SignupDTO(CamelModel):
    name: Name = checked()
    email: Email = checked()
    password: Password = checked()


class LoginRequestDTO(CamelModel):
    email: Email = checked()
    password: Password = checked()


class OnBoardNewDriverDTO(CamelModel):
    vehicle_id: str | None = None


# ---------------------------------------------------------------- rides

class RideRequestBody(CamelModel):
    """Body of /rider/requestRide and /rider/getPricing."""

    pickup_location: PointDTO
    dropoff_location: PointDTO
    payment_method: PaymentMethod | None = None


class RideRequestDTO(CamelModel):
    id: int
    pickup_location: Point = None
    dropoff_location: Point = None
    requested_time: datetime | None = None
    rider: RiderDTO | None = None
    payment_method: PaymentMethod | None = None
    ride_request_status: RideRequestStatus | None = None
    fare: float | None = None


class RideDTO(CamelModel):
    id: int
    pickup_location: Point = None
    dropoff_location: Point = None
    created_time: datetime | None = None
    rider: RiderDTO | None = None
    driver: DriverDTO | None = None
    payment_method: PaymentMethod | None = None
    ride_status: RideStatus | None = None
    otp: str | None = None
    fare: float | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None


class RideStartDTO(CamelModel):
    otp: str


class RatingDTO(CamelModel):
    ride_id: int
    rating: int


class DriverAvailibilityDTO(CamelModel):
    is_available: bool


class DriverLocationDTO(CamelModel):
    """Sent by the driver app over STOMP to /app/driver/location."""

    user_id: int
    coordinates: Coordinates


# ---------------------------------------------------------------- wallet

class AddWalletValueDTO(CamelModel):
    amount: float | None = checked()

    @field_validator("amount")
    @classmethod
    def check_amount(cls, value: float | None) -> float:
        if value is None:
            raise invalid("Amount is required")
        if value < 1:
            raise invalid("Amount must be at least 1")
        if value > 100000:
            raise invalid("Amount can be at most 100000 per top-up")
        return value


class WalletTransactionDTO(CamelModel):
    id: int
    amout: float | None = None  # (sic) the frontend reads "amout"
    transaction_type: TransactionType | None = None
    transaction_method: TransactionMethod | None = None
    ride: RideDTO | None = None
    time_stamp: datetime | None = None


class WalletDTO(CamelModel):
    id: int
    user: UserDTO
    balance: float | None = 0.0
    transactions: list[WalletTransactionDTO] = []


# ---------------------------------------------------------------- paging

class SortInfo(BaseModel):
    empty: bool
    sorted: bool
    unsorted: bool


class PageableInfo(CamelModel):
    page_number: int
    page_size: int
    sort: SortInfo
    offset: int
    paged: bool = True
    unpaged: bool = False


class Page(CamelModel, Generic[T]):
    """One page of results: the items plus paging metadata."""

    content: list[T]
    pageable: PageableInfo
    last: bool
    total_elements: int
    total_pages: int
    first: bool
    size: int
    number: int
    sort: SortInfo
    number_of_elements: int
    empty: bool

    @classmethod
    def of(cls, content: list[T], page: int, size: int, total: int) -> "Page[T]":
        total_pages = math.ceil(total / size)
        sort = SortInfo(empty=False, sorted=True, unsorted=False)
        return cls(
            content=content,
            pageable=PageableInfo(page_number=page, page_size=size, sort=sort, offset=page * size),
            last=page + 1 >= total_pages,
            total_elements=total,
            total_pages=total_pages,
            first=page == 0,
            size=size,
            number=page,
            sort=sort,
            number_of_elements=len(content),
            empty=not content,
        )
