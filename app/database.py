"""
database.py

This module contains the application's database configuration.

Its responsibilities are:

1. Load the database URL from the .env file.
2. Create the SQLAlchemy asynchronous engine.
3. Create a factory for generating database sessions.
4. Define the Base class used by ORM models.
5. Provide a FastAPI dependency that gives each request its own session.
"""

import os
from collections.abc import AsyncGenerator
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


# ---------------------------------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# ---------------------------------------------------------------------------

# __file__ represents the path of the current Python file.
#
# If database.py is located at:
#
#     D:\Gan\app\database.py
#
# then:
#
#     Path(__file__)
#
# represents:
#
#     D:\Gan\app\database.py
#
# `.resolve()` converts it to an absolute path.
#
# `.parent` returns the directory containing database.py:
#
#     D:\Gan\app
#
# Finally, `/ ".env"` constructs:
#
#     D:\Gan\app\.env
#
# Using an explicit path is safer than calling load_dotenv() without a path,
# because it works regardless of the directory from which Uvicorn is started.
ENV_PATH = Path(__file__).resolve().parent / ".env"


# Read the variables from the .env file and place them into the process
# environment.
#
# For example, if .env contains:
#
#     DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/mydb
#
# it becomes available through:
#
#     os.getenv("DATABASE_URL")
#
# Important:
# load_dotenv() does not return the DATABASE_URL. It loads all variables
# from the file into the environment.
load_dotenv(dotenv_path=ENV_PATH)


# This print statement is useful while learning or debugging.
# It confirms which .env file Python is attempting to load.
#
# Do not print DATABASE_URL directly because it may contain a database
# username and password.
print(f"Loaded environment file from: {ENV_PATH}")


# Read DATABASE_URL from the environment.
#
# os.getenv() returns:
#
# - A string if DATABASE_URL exists.
# - None if DATABASE_URL does not exist.
#
# Example PostgreSQL async URL:
#
#     postgresql+asyncpg://postgres:password@localhost:5432/mydb
#
# Breakdown:
#
#     postgresql  -> database type/dialect
#     asyncpg     -> asynchronous PostgreSQL driver
#     postgres    -> database username
#     password    -> database password
#     localhost   -> database server
#     5432        -> PostgreSQL port
#     mydb        -> database name
DATABASE_URL = os.getenv("DATABASE_URL")


# Fail immediately with a clear error if DATABASE_URL is missing.
#
# Without this check, SQLAlchemy would receive None, and the resulting error
# would be less clear.
if not DATABASE_URL:
    raise RuntimeError(
        f"DATABASE_URL is not configured. Check the environment file: {ENV_PATH}"
    )


# ---------------------------------------------------------------------------
# 2. CREATE THE ASYNCHRONOUS ENGINE
# ---------------------------------------------------------------------------

# The engine is the main SQLAlchemy object responsible for communication
# with the database.
#
# Think about it this way:
#
#     FastAPI application
#             |
#          Session
#             |
#          Engine
#             |
#      Connection pool
#             |
#         Database
#
# The engine:
#
# - Stores the database connection configuration.
# - Manages a pool of database connections.
# - Uses the configured database driver.
# - Creates connections when the application needs them.
# - Reuses connections instead of opening a brand-new physical connection
#   for every query.
#
# The engine itself is not an individual database connection.
# It is a long-lived object that manages database connectivity.
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,

    # When echo=True, SQLAlchemy logs generated SQL statements.
    #
    # Example:
    #
    #     SELECT users.id, users.name FROM users
    #
    # This is useful while learning and debugging.
    #
    # In production, it is commonly disabled because:
    #
    # - It generates a large amount of log output.
    # - SQL parameters may contain sensitive information.
    # - Excessive logging can affect performance.
    echo=True,
)


# ---------------------------------------------------------------------------
# 3. CREATE THE ASYNC SESSION FACTORY
# ---------------------------------------------------------------------------

# async_sessionmaker does not create one permanent session here.
#
# It creates a session factory.
#
# Later, whenever we call:
#
#     AsyncSessionLocal()
#
# the factory creates a new AsyncSession object.
#
# A session represents a unit of work with the database. It is used to:
#
# - Add ORM objects.
# - Update ORM objects.
# - Delete ORM objects.
# - Execute SELECT statements.
# - Flush pending changes.
# - Commit transactions.
# - Roll back failed transactions.
#
# One session should generally be created per FastAPI request.
#
# Do not create one global AsyncSession and share it among requests.
# AsyncSession represents mutable transaction state and should not be shared
# by multiple concurrent tasks. SQLAlchemy documents that each concurrent
# task should use a separate AsyncSession.
AsyncSessionLocal = async_sessionmaker(
    # bind connects each session created by this factory to our async engine.
    bind=engine,

    # Explicitly tells the factory to create AsyncSession objects.
    #
    # This is usually optional because async_sessionmaker already knows how
    # to create AsyncSession, but keeping it can make the intention clear.
    class_=AsyncSession,

    # The correct parameter is expire_on_commit, not expire_on_comit.
    #
    # By default, SQLAlchemy may expire ORM object attributes after commit.
    # An expired value must be loaded again from the database when accessed.
    #
    # In asynchronous code, implicit database loading can be inconvenient
    # because database I/O must normally be explicitly awaited.
    #
    # False keeps already loaded values available after commit.
    expire_on_commit=False,
)


# ---------------------------------------------------------------------------
# 4. CREATE THE DECLARATIVE BASE CLASS
# ---------------------------------------------------------------------------

# All ORM model classes will inherit from Base.
#
# Base maintains SQLAlchemy metadata containing information about all tables
# declared by the application.
#
# Example model:
#
#     from sqlalchemy.orm import Mapped, mapped_column
#
#     class User(Base):
#         __tablename__ = "users"
#
#         id: Mapped[int] = mapped_column(primary_key=True)
#         name: Mapped[str]
#
# Because User inherits from Base, SQLAlchemy recognizes it as an ORM model
# and adds its table information to:
#
#     Base.metadata
#
# Important:
# Defining Base does not create any database tables by itself.
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# 5. FASTAPI DATABASE-SESSION DEPENDENCY
# ---------------------------------------------------------------------------

# This dependency creates one AsyncSession for a request.
#
# AsyncGenerator[AsyncSession, None] means:
#
# - The function asynchronously yields an AsyncSession.
# - It does not receive values back through yield.
#
# The type annotation is not mandatory at runtime, but it improves:
#
# - Readability
# - Editor autocomplete
# - Static type checking
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    # Calling AsyncSessionLocal()  creates a new AsyncSession.
    #
    # `async with` manages the session's lifecycle:
    #
    # 1. Enter the session context.
    # 2. Yield the session to the FastAPI endpoint.
    # 3. Wait for the endpoint to finish.
    # 4. Close the session when the context exits.
    #
    # The session is also closed if an exception occurs.
    async with AsyncSessionLocal() as session:
        # yield temporarily transfers the session to the endpoint.
        #
        # FastAPI treats a dependency containing yield similarly to an
        # asynchronous context manager.
        #
        # Code before yield:
        #     Runs before the endpoint.
        #
        # The yielded value:
        #     Is injected into the endpoint.
        #
        # Code/context cleanup after yield:
        #     Runs after the endpoint finishes.
        yield session