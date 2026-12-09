from sqlalchemy import select, or_, func, aliased
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.post import Post
from app.schemas.user import UserCreate, UserUpdate
from sqlalchemy.orm import joinedload, selectinload, contains_eager
from app.models.post import Post

async def create_user(db: AsyncSession, user_data: UserCreate) -> User:
    
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        age=user_data.age,
        is_active=user_data.is_active
    )
    # new_user = User(**user_data.dict())
    db.add(new_user)
    await db.commit()
    # await db.refresh(new_user) # This is must when expire_on_commit=True (default) in the sessionmaker, otherwise the object will be expired and accessing its attributes will raise an error.
    # return new_user # This works if expire_on_commit=False is set in the sessionmaker, 
    return new_user

# # Lazy Loading
# async def get_all_users(db:AsyncSession):
#     result = await db.execute(select(User))
#     # here we are fetching all the videos and we can see all the users

#     users = result.scalars().all()

#     return users 

# Egar Loading
# async def get_all_users(db:AsyncSession):

#     users = (select(User).options(joinedload(User.posts), joinedload(User.profile)))

#     res = await db.scalars(users)

#     return res.unique().all() 


# async def get_all_users(db:AsyncSession):

#     users = (select(User).options(selectinload(User.posts), joinedload(User.profile)))

#     res = await db.scalars(users)

#     return res.unique().all() 


# async def get_all_users(db:AsyncSession):

#     users = (select(User).join(User.post).where(Post.title=="New Post").options(contains_eager(User.posts)))

#     res = await db.scalars(users)

#     return res.unique().all() 


# async def get_all_users(db:AsyncSession):

#     # users =  select(User).where(
#     #     User.posts.any(Post.title=="New Post")
#     # )

#     # res = await db.scalars(users)

#     # return res.unique().all() 

# We get all the records of the user Roy
# async def get_all_users(db:AsyncSession):

#     users =  select(Post).where(
#         Post.user.has(User.name=="Roy")
#     )

#     res = await db.scalars(users)

#     return res.all() 

# async def get_all_users(db:AsyncSession):

#     roy_post1 = aliased(Post)
#     roy_post2 = aliased(Post)

#     # users = select(User).join(User.posts.of_type(roy_post1)).join(User.posts.of_type(roy_post2)).where(roy_post1.title=="Roy Post1", roy_post2.title=="Roy Post2")
    
#     users = select(User).where(User.posts.any(Post.title=="Roy Post1"), User.posts.any(Post.title=="Roy Post2"))
#     res = await db.scalars(users)

#     return res.all() 

async def get_all_users(db:AsyncSession):

    # total_posts = (select(func.count(Post.id)).where(Post.user_id == 3))
    # total_posts = (select(func.sum(Post.views)).where(Post.user_id == 3))
    #total_posts = (select(func.avg(Post.views)).where(Post.user_id == 3))
    # total_posts = (select(func.max(Post.views)).where(Post.user_id == 3))
    # total_posts = (select(func.min(Post.views)).where(Post.user_id == 3))
   
    # min_views = select(func.min(Post.views)).scalar_subquery()
    # max_views = select(func.max(Post.views)).scalar_subquery()


    # posts = (select(Post).where((Post.views == min_views) | (Post.views == max_views)))

    # total_posts = (select(User.id, User.name.label("username"), func.count(Post.id).label("total_posts")).join(User.posts).group_by(User.id))
    # total_posts = (select(User.id, User.name.label("username"), func.count(Post.id).label("total_posts")).outerjoin(User.posts).group_by(User.id))
    total_posts = (select(User.id, User.name.label("username"), func.count(Post.id).label("total_posts")).outerjoin(User.posts).group_by(User.id).having(func.count(Post.id) > 3))

    res = await db.execute(total_posts).all()

    return [
        {"id":result.id, "username":result.username, "total_posts":result.total_posts} for result in res
    ]





async def get_users(db:AsyncSession, search:str|None=None, min_age:int | None =None, max_age:int |None=None, is_active:bool|None=None, sort_by:str = "id", sort_order:str="asc", page:int=0, page_size:int=10) -> list[User]:
    filters = []

    if search:
        search_term = f"%{search}%"

        filters.append(
            or_(
                User.name.ilike(search_term),
                User.email.ilike(search_term)
            )
            )

    if min_age is not None:
        filters.append(User.age >= min_age)

    if max_age is not None:
        filters.append(User.age <= max_age)

    if is_active is not None:
        filters.append(User.is_active.is_(is_active))

    count_users = (
        select(func.count()) 
        .select_From(User)  
        .where(*filters)
        )

    total = await db.scalar(count_users)

    users = select(User).where(*filters)

    sort_columns = {
        "id": User.id,
        "name": User.name,
        "age":User.age,
        "created_at":User.created_at
        }

    sort_column = sort_columns.get(sort_by, User.id)

    if sort_order == "desc":
        users = users.order_by(sort_column.desc())
    else:
        users = users.order_by(sort_column.asc())

    offset = (page -1)* page_size

    users = users.offset(offset).limit(page_size)

    result = await db.scalars(users)

    return {
        "total": total or 0,
        "page":page,
        "page_size":page_size,
        "items":result.all()
        }

# async def get_users(db:AsyncSession,skip:int=0, limit:int=100) -> list[User]:
#     users = (select(User).order_by(User.id).offset(skip).limit(limit))
#     result = await db.scalars(users)
#     return result.all()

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