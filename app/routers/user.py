from fastapi import APIRouter, Depends, HTTPException, status, Query

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserListResponse, UserUpdateBulk
from app.database import get_db

from app.service import user as user_service

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user_data:UserCreate, db:AsyncSession=Depends(get_db)):
  try:
    return await user_service.create_user(db,user_data)
  except IntegrityError:
    await db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User with this email or data already exists")

@router.get("/", response_model=UserListResponse)
async def get_users(search:str|None=None, min_age:int | None=Query(defalut=None, ge=18), max_age:int | None=Query(defalut=None, ge=18), is_active:bool|None=None, sort_by:str = "id", sort_order:str="asc", page:int=Query(deafult=10, ge=1, le=100), page_size:int=Query(deafult=1, ge=1, le=100), db:AsyncSession=Depends(get_db)):

  if min_age is not None and max_age is not None and min_age > max_age:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="min_age cannot be greater than max_age")

  if sort_by not in ["id", "name", "age", "created_at"]:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sort_by value. Must be one of: id, name, age, created_at")

  if sort_order not in ["asc", "desc"]:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sort_order value. Must be 'asc' or 'desc'")
  
  return await user_service.get_users(db, search, min_age, max_age, is_active, sort_by, sort_order, page, page_size)

# @router.get("/", response_model=list[UserResponse], status_code=status.HTTP_200_OK)
# async def get_users(skip:int=0, limit:int=10, db:AsyncSession=Depends(get_db)):
#   if skip < 0 or limit < 1 or limit > 100:
#     raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Pagination")
#   return await user_service.get_users(db, skip, limit)

@router.get("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_user(user_id:int, db:AsyncSession=Depends(get_db)):
  user = await user_service.get_user(db, user_id)
  if not user:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  return user

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id:int, user_data:UserUpdate, db:AsyncSession=Depends(get_db)):
  user = await user_service.get_user(db, user_id)
  if not user:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found") 
  try:
    return await user_service.update_user(db, user_id, user_data)
  except IntegrityError:
    await db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User with this email or data already exists")



# @router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT) # If this status code is used we can't see the message
@router.delete("/{user_id}")
async def delete_user(user_id:int, db:AsyncSession=Depends(get_db)):
  user = await user_service.get_user(db, user_id)

  # user = await db.get(User, user_id)
  if not user:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  await user_service.delete_user(db, user)
  return {
          "message": "User deleted successfully"
          }

# Egar Loading Route
@router.get("/all/users")
async def get_all_users(db:AsyncSession=Depends(get_db)):
  return await user_service.get_all_users(db)


@router.post("/bulk/upload", response_model=list[UserResponse])
async def bulk_create_users(user_datas:list[UserCreate], db:AsyncSession=Depends(get_db)):
  if not user_datas:
    raise HTTPException(status_code=400,detail="No user data provided!")

  return await user_service.bulk_create_users(db,user_datas)

@router.post("/bulk/upload/batches", response_model=dict)
async def bulk_create_users(user_datas:list[UserCreate], db:AsyncSession=Depends(get_db), batch_size:int=100):
  if not user_datas:
    raise HTTPException(status_code=400,detail="No user data provided!")

  return await user_service.bulk_create_users_batches(db,user_datas, batch_size)

@router.patch("/bulk/update", response_model=dict)
async def bulk_create_users(user_datas:list[UserUpdateBulk], db:AsyncSession=Depends(get_db)):
  if not user_datas:
    raise HTTPException(status_code=400,detail="No user data provided!")

  return await user_service.bulk_update_users(db,user_datas)

@router.delete("/bulk/delete", response_model=dict)
async def bulk_Delete_users(user_ids:list[int], db:AsyncSession=Depends(get_db)):
  if not user_ids:
    raise HTTPException(status_code=400, detail="No user ids provided!")

  return await user_service.bulk_delete_users(db, user_ids)