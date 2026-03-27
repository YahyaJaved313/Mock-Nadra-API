"""Admin endpoints: user management and audit log access."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.limiter import limiter
from app.database import get_db
from app.dependencies import require_role
from app.models.audit import AuditLog
from app.models.user import RoleEnum, User
from app.schemas.user import UserResponse

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserResponse])
@limiter.limit(settings.RATE_LIMIT_ADMIN)
async def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.ADMIN)),
):
    """List all API users. ADMIN only."""
    offset = (page - 1) * page_size
    result = await db.execute(
        select(User).order_by(User.created_at.desc()).offset(offset).limit(page_size)
    )
    users = result.scalars().all()
    return users


@router.patch("/users/{user_id}/role")
@limiter.limit(settings.RATE_LIMIT_ADMIN)
async def update_user_role(
    request: Request,
    user_id: int,
    role: RoleEnum = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.ADMIN)),
):
    """Change a user's role. ADMIN only."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found",
        )

    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role",
        )

    user.role = role
    await db.flush()
    await db.refresh(user)

    return {"detail": f"User {user.username} role updated to {role.value}"}


@router.get("/audit-logs")
@limiter.limit(settings.RATE_LIMIT_ADMIN)
async def get_audit_logs(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.ADMIN)),
):
    """View audit logs. ADMIN only."""
    offset = (page - 1) * page_size

    # Get total count
    count_result = await db.execute(select(func.count(AuditLog.id)))
    total = count_result.scalar()

    # Get paginated logs
    result = await db.execute(
        select(AuditLog)
        .order_by(AuditLog.timestamp.desc())
        .offset(offset)
        .limit(page_size)
    )
    logs = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "results": [
            {
                "id": log.id,
                "user_id": log.user_id,
                "username": log.username,
                "endpoint": log.endpoint,
                "method": log.method,
                "response_status": log.response_status,
                "ip_address": log.ip_address,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            }
            for log in logs
        ],
    }
