from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

router = APIRouter()


class UserOut(BaseModel):
    id: int
    email: str
    name: str | None = None


@router.get("/", response_model=List[UserOut])
def list_users():
    return [{"id": 1, "email": "alice@example.com", "name": "Alice"}]


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    return {"id": user_id, "email": "user@example.com"}
