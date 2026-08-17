from fastapi import APIRouter

router = APIRouter()


@router.get("/overview")
def overview():
    return {"views": 1234, "engagement": 56}
