from enum import StrEnum


class Role(StrEnum):
    ADMIN = "ADMIN"
    DRIVER = "DRIVER"
    RIDER = "RIDER"


class PaymentMethod(StrEnum):
    CASH = "CASH"
    WALLET = "WALLET"


class PaymentStatus(StrEnum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    REFUNDED = "REFUNDED"


class RideRequestStatus(StrEnum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class RideStatus(StrEnum):
    CANCELLED = "CANCELLED"
    CONFIRMED = "CONFIRMED"
    ENDED = "ENDED"
    ONGOING = "ONGOING"


# The two enums below are stored in the database by position (0, 1), so keep
# the member order unchanged.
class TransactionMethod(StrEnum):
    RIDE = "RIDE"
    BANKING = "BANKING"


class TransactionType(StrEnum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
