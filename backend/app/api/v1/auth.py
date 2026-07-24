from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class SignupIn(BaseModel):
    email: str
    password: str
    name: str | None = None


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/signup")
def signup(data: SignupIn):
    return {"status": "ok", "user": {"email": data.email}}


@router.post("/login")
def login(data: LoginIn):
    return {"access_token": "fake-token", "token_type": "bearer"}
