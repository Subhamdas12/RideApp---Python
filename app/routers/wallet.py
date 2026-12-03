from fastapi import APIRouter

from app.api_response import ApiResponse
from app.config import settings
from app.database import DbSession
from app.exceptions import ResourceNotFoundException
from app.schemas import AddWalletValueDTO, WalletDTO
from app.security import CurrentUser
from app.services import wallet as wallet_service

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("/getMyWallet", response_model=ApiResponse[WalletDTO])
def get_my_wallet(user: CurrentUser, db: DbSession):
    return ApiResponse(data=wallet_service.get_my_wallet(db, user))


@router.post("/add_value", response_model=ApiResponse[WalletDTO], include_in_schema=False)
def add_value(body: AddWalletValueDTO, user: CurrentUser, db: DbSession):
    """Test-only top-up: adds money to the signed-in user's own wallet, with no
    real payment. Hidden from the API docs, and answers 404 when
    WALLET_ADD_VALUE_ENABLED=false (turn it off for real deployments)."""
    if not settings.wallet_add_value_enabled:
        raise ResourceNotFoundException("Not found")
    return ApiResponse(data=wallet_service.add_value_to_my_wallet(db, user, body.amount))
