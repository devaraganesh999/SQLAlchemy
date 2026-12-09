"""
main.py

This is the main entry point of the FastAPI application.

Its responsibilities currently are:

1. Create the FastAPI application.
2. Define the home endpoint.
3. Define a health-check endpoint.
4. Check whether the database can accept queries.
5. Dispose of the database engine when the application shuts down.
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine, get_db
from app.routers.user import router as user_router
from app.routers.post import router as post_router
from app.routers.profile import router as profile_router

# ---------------------------------------------------------------------------
# 1. APPLICATION LIFESPAN
# ---------------------------------------------------------------------------

# The lifespan function manages resources that belong to the entire
# application rather than to one individual request.
#
# Code before yield runs when FastAPI starts.
# Code after yield runs when FastAPI shuts down.
#
# The engine is created only once for the application. It must not be created
# inside every endpoint because it manages a connection pool intended to be
# reused across requests.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP SECTION
    #
    # At this point, the application is starting.
    #
    # create_async_engine() configures the engine, but it does not necessarily
    # open a database connection immediately. SQLAlchemy normally connects
    # when the first database operation needs a connection.

    yield

    # SHUTDOWN SECTION
    #
    # Dispose of the engine's connection pool during application shutdown.
    #
    # This tells SQLAlchemy to close pooled database connections cleanly.
    await engine.dispose()


# ---------------------------------------------------------------------------
# 2. CREATE THE FASTAPI APPLICATION
# ---------------------------------------------------------------------------

app = FastAPI(
    # This title appears in the generated OpenAPI documentation.
    #
    # Swagger UI is generally available at:
    #
    #     http://127.0.0.1:8000/docs
    #
    # ReDoc is generally available at:
    #
    #     http://127.0.0.1:8000/redoc
    title="My SQLAlchemy App",

    # Connect the application lifespan manager to FastAPI.
    lifespan=lifespan,
)


app.include_router(user_router)
app.include_router(post_router)
app.include_router(profile_router)
# ---------------------------------------------------------------------------
# 3. HOME ENDPOINT
# ---------------------------------------------------------------------------

# @app.get("/") registers an HTTP GET endpoint for the "/" path.
#
# When a request is sent to:
#
#     GET http://127.0.0.1:8000/
#
# FastAPI calls the home() function.
@app.get("/")
async def home():
    # FastAPI converts this Python dictionary into a JSON response.
    return {
        "message": "Advanced SQLAlchemy App Started",
    }


# ---------------------------------------------------------------------------
# 4. DATABASE HEALTH-CHECK ENDPOINT
# ---------------------------------------------------------------------------

# This endpoint verifies that:
#
# - The application can obtain a connection.
# - The database server is reachable.
# - Authentication succeeds.
# - The database can execute a basic SQL statement.
#
# A successful response does not prove that every application table exists.
# It only proves that a basic database operation succeeded.
@app.get("/health")
async def health_check():
    # engine.connect() obtains a connection from the engine's connection pool.
    #
    # `async with` guarantees that the connection is returned to the pool when
    # this block finishes, even if executing the SQL statement fails.
    async with engine.connect() as connection:
        # exec_driver_sql() executes a raw SQL string using the underlying
        # database driver.
        #
        # SELECT 1 is commonly used as a lightweight connectivity test.
        # It returns the number 1 and does not read or modify application data.
        await connection.exec_driver_sql("SELECT 1")

    # This response is returned only if obtaining a connection and executing
    # SELECT 1 both succeed.
    #
    # If the database connection fails, FastAPI will produce an error response
    # unless you add explicit exception handling.
    return {
        "status": "healthy",
        "database": "connected",
    }


# ---------------------------------------------------------------------------
# 5. EXAMPLE ENDPOINT USING THE DATABASE-SESSION DEPENDENCY
# ---------------------------------------------------------------------------

# Annotated combines:
#
# - The parameter's Python type: AsyncSession
# - FastAPI's dependency instruction: Depends(get_db)
#
# FastAPI will:
#
# 1. Call get_db().
# 2. Create an AsyncSession.
# 3. Inject that session into the endpoint.
# 4. Run the endpoint.
# 5. Close the session after the endpoint finishes.
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


@app.get("/database-test")
async def database_test(session: DatabaseSession):
    # text() creates a SQLAlchemy textual SQL expression.
    #
    # session.execute() sends the statement to the database using the
    # connection managed by this session.
    result = await session.execute(text("SELECT 1"))

    # scalar_one() expects exactly one row containing one value.
    value = result.scalar_one()

    return {
        "database_result": value,
    }