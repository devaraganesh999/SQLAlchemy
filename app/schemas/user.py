from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UserCreate(BaseModel):
    name:str=Field(min_length=2, max_length=100)
    email:EmailStr
    age:int=Field(ge=18)
    is_active:bool

class UserUpdate(BaseModel):
    name:str|None = Field(default=None, min_length=2,max_length=100)
    email:EmailStr|None = Field(default=None)
    age:int|None = Field(default=None, ge=18)

class UserUpdateBulk(BaseModel):
    id:int
    name:str|None = Field(default=None, min_length=2,max_length=100)
    email:EmailStr|None = Field(default=None)
    age:int|None = Field(default=None, ge=18)

class UserbulkDelete(BaseModel):
    ids:list[int]

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:int
    name:str
    email:EmailStr
    age:int
    is_active:bool
    created_at:datetime

class UserListResponse(BaseModel):
    total:int
    page:int
    page_size:int
    items:list[UserResponse]

    