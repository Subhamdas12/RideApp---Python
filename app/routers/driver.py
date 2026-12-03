from typing import Annotated

from fastapi import APIRouter, Query

from app.api_response import ApiResponse
from app.database import DbSession
from app.schemas import (
    DriverAvailibilityDTO,
    DriverDTO,
    Page,
    RatingDTO,
    RideDTO,
    RiderDTO,
    RideStartDTO,
)
from app.security import CurrentUser
from app.services import driver as driver_service

router = APIRouter(prefix="/driver", tags=["driver"])

PageOffset = Annotated[int, Query(alias="pageOffset", ge=0)]
PageSize = Annotated[int, Query(alias="pageSize", ge=1, le=1000)]


@router.post("/acceptRide/{ride_request_id}", response_model=ApiResponse[RideDTO])
def accept_ride(ride_request_id: int, user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.accept_ride(db, user, ride_request_id))


@router.post("/startRide/{ride_id}", response_model=ApiResponse[RideDTO])
def start_ride(ride_id: int, body: RideStartDTO, user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.start_ride(db, user, ride_id, body.otp))


@router.post("/endRide/{ride_id}", response_model=ApiResponse[RideDTO])
def end_ride(ride_id: int, user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.end_ride(db, user, ride_id))


@router.post("/cancelRide/{ride_id}", response_model=ApiResponse[RideDTO])
def cancel_ride(ride_id: int, user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.cancel_ride(db, user, ride_id))


@router.post("/rateRider", response_model=ApiResponse[RiderDTO])
def rate_rider(body: RatingDTO, user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.rate_rider(db, user, body.ride_id, body.rating))


@router.get("/getMyProfile", response_model=ApiResponse[DriverDTO])
def get_my_profile(user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.get_my_profile(db, user))


@router.get("/getMyRides", response_model=ApiResponse[Page[RideDTO]])
def get_all_my_rides(user: CurrentUser, db: DbSession, page_offset: PageOffset = 0, page_size: PageSize = 10):
    return ApiResponse(data=driver_service.get_all_my_rides(db, user, page_offset, page_size))


@router.post("/setDriverAvailibility", response_model=ApiResponse[DriverDTO])
def set_driver_availability(body: DriverAvailibilityDTO, user: CurrentUser, db: DbSession):
    return ApiResponse(data=driver_service.set_driver_availability(db, user, body.is_available))
