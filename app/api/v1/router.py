from fastapi import APIRouter

from app.api.v1.endpoints import items, users

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


router.include_router(users.router)
router.include_router(items.router)
