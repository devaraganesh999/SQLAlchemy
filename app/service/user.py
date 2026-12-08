from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, UserResponse

async def create_user(db: AsyncSession, user_data: UserCreate) -> UserResponse:
    
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        age=user_data.age,
        is_active=user_data.is_active
    )
    # new_user = User(**user_data.dict())
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user) # This is must when expire_on_commit=True (default) in the sessionmaker, otherwise the object will be expired and accessing its attributes will raise an error.
    # return new_user # This works if expire_on_commit=False is set in the sessionmaker, 

async def get_users(db:AsyncSession,skip:int=0, limit:int=100) -> list[UserResponse]:
    users = (select(User).order_by(User.id).offset(skip).limit(limit))
    result = await db.scalars(users)
    return result.all()

async def get_user(db:AsyncSession, user_id:int):
    return await db.get(User, user_id)

async def update_user(db:AsyncSession, user_id:int, user_data:UserUpdate):

    user = await db.get(User, user_id)

    if not user:
        return None

    update_data = user_data.dict(exclude_unset=True) # exlude_unset=True means that only the fields that were provided in the request will be included in the update_data dictionary. This allows for partial updates, where only the fields that are provided will be updated, and the rest will remain unchanged.
    for field, value in update_data.items():
        if field == "email" and value is not None:
            value = str(value)
        setattr(user, field, value)

    await db.commit()
    return user

async def delete_user(db:AsyncSession, user:User):
    await db.delete(user)
    await db.commit()
    return True