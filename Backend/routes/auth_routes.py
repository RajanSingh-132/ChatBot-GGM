from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from database.mongo import users_collection
from utils.jwt_handler import create_access_token, hash_password, verify_password

router = APIRouter()


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@router.post("/register")
async def register_user(data: RegisterRequest):
    existing_user = users_collection.find_one({"email": data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    user_data = {
        "email": data.email,
        "password_hash": hash_password(data.password),
        "created_at": datetime.utcnow()
    }
    users_collection.insert_one(user_data)
    return {"message": "User registered successfully"}


@router.post("/login")
async def login_user(data: LoginRequest):
    user = users_collection.find_one({"email": data.email})
    if not user or not verify_password(data.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token_data = {"sub": str(user.get("_id")), "email": user.get("email")}
    access_token = create_access_token(token_data)
    return {"access_token": access_token, "token_type": "bearer"}
