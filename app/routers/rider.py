from fastapi import APIRouter, Depends

from app.api_response import ApiResponse
from app.database import DbSession
from app.routers.driver import PageOffset, PageSize
from app.schemas import DriverDTO, Page, RatingDTO, RideDTO, RideRequestBody, RideRequestDTO, RiderDTO
from app.security import CurrentUser, get_current_user
from app.services import rider as rider_service

router = APIRouter(prefix="/rider", tags=["rider"])


@router.post("/requestRide", response_model=ApiResponse[RideRequestDTO])
def request_ride(body: RideRequestBody, user: CurrentUser, db: DbSession):
    return ApiResponse(data=rider_service.request_ride(db, user, body))


@router.post("/cancelRide/{ride_id}", response_model=ApiResponse[RideDTO])
def cancel_ride(ride_id: int, user: CurrentUser, db: DbSession):
    return ApiResponse(data=rider_service.cancel_ride(db, user, ride_id))


@router.post("/cancelRideRequest/{ride_request_id}", response_model=ApiResponse[RideRequestDTO])
def cancel_ride_request(ride_request_id: int, user: CurrentUser, db: DbSession):
    """Cancel a request that no driver has accepted yet."""
    return ApiResponse(data=rider_service.cancel_ride_request(db, user, ride_request_id))


@router.post("/rateDriver", response_model=ApiResponse[DriverDTO])
def rate_driver(body: RatingDTO, user: CurrentUser, db: DbSession):
    return ApiResponse(data=rider_service.rate_driver(db, user, body.ride_id, body.rating))


@router.get("/getMyProfile", response_model=ApiResponse[RiderDTO])
def get_my_profile(user: CurrentUser, db: DbSession):
    return ApiResponse(data=rider_service.get_my_profile(db, user))


@router.post("/getPricing", response_model=ApiResponse[float], dependencies=[Depends(get_current_user)])
def get_pricing(body: RideRequestBody):
    return ApiResponse(data=rider_service.get_pricing(body))


@router.get("/getMyRides", response_model=ApiResponse[Page[RideDTO]])
def get_all_my_rides(user: CurrentUser, db: DbSession, page_offset: PageOffset = 0, page_size: PageSize = 10):
    return ApiResponse(data=rider_service.get_all_my_rides(db, user, page_offset, page_size))
