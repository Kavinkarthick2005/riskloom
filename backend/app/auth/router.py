import firebase_admin.auth
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.middleware import get_current_user, scheme
from app.auth.schemas import SyncResponse, UserProfile, UserUpdate
from app.db.models import User, UserRole
from app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/sync", response_model=SyncResponse)
async def sync_user(
    token: str = Depends(scheme),
    db: AsyncSession = Depends(get_db)
):
    """
    Validates the Firebase JWT. If the user doesn't exist in PostgreSQL, 
    creates a new record with the INVESTOR role.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token required"
        )
    
    try:
        # Decode and verify the Firebase token
        decoded_token = firebase_admin.auth.verify_id_token(token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {str(e)}"
        )
    
    firebase_uid = decoded_token.get("uid")
    email = decoded_token.get("email")
    # Firebase display name might be available
    username = decoded_token.get("name")
    
    # Check if user already exists in our database
    query = select(User).where(User.firebase_uid == firebase_uid)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    is_new_user = False
    if not user:
        # Create new user record
        is_new_user = True
        user = User(
            firebase_uid=firebase_uid,
            email=email,
            username=username,
            role=UserRole.INVESTOR
        )
        db.add(user)
        # Session commit is handled by the get_db dependency on yield exit,
        # but we call it here to ensure user_id is generated and accessible.
        await db.flush()
    
    return SyncResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_new_user=is_new_user
    )

@router.get("/me", response_model=UserProfile)
async def get_me(current_user: User = Depends(get_current_user)):
    """
    Returns the authenticated user's profile.
    """
    return current_user

@router.put("/profile", response_model=UserProfile)
async def update_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Updates user settings like username, base currency, and alert preferences.
    """
    if payload.username is not None:
        current_user.username = payload.username
    if payload.base_currency is not None:
        current_user.base_currency = payload.base_currency
    if payload.email_alerts is not None:
        current_user.email_alerts = payload.email_alerts
    
    # Commit changes
    await db.flush()
    
    return current_user
