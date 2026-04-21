from typing import Callable
import firebase_admin.auth
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.db.session import get_db
# Import to ensure firebase is initialized
from app.auth import firebase_init

# OAuth2 scheme for JWT token extraction
scheme = OAuth2PasswordBearer(tokenUrl="token", auto_error=False)

async def get_current_user(
    token: str = Depends(scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Dependency that validates the Firebase JWT token and returns the corresponding database User.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token required"
        )
    
    try:
        # Validate JWT using Firebase Admin SDK
        decoded_token = firebase_admin.auth.verify_id_token(token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {str(e)}"
        )
    
    firebase_uid = decoded_token.get("uid")
    
    # Query for the user in PostgreSQL
    query = select(User).where(User.firebase_uid == firebase_uid)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found. Please register first."
        )
    
    return user

def require_role(allowed_roles: list[str]) -> Callable:
    """
    Factory function that returns a dependency to check for specific user roles.
    """
    async def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role in {allowed_roles}, but user has role '{user.role}'"
            )
        return user
    return role_checker
