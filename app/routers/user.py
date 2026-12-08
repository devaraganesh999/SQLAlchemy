from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.database import get_db

from app.service import user as user_service

router = APIRouter(
    prefix="/users",
    tags=["users"]
)