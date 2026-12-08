# Connecting FastAPI to PostgreSQL Using Async SQLAlchemy

## Introduction

This document explains how a FastAPI application connects to a PostgreSQL database using SQLAlchemy's asynchronous API.

It focuses on the complete flow:

```text
HTTP Request
    ↓
FastAPI Endpoint
    ↓
FastAPI Dependency
    ↓
AsyncSession
    ↓
AsyncEngine
    ↓
Connection Pool
    ↓
Database Connection
    ↓
PostgreSQL
```

The main goals are to understand:

- What an SQLAlchemy session is
- Where and when a session is created
- How FastAPI receives a session
- How a session communicates with the engine
- What the SQLAlchemy engine does
- What a connection pool is
- What is actually stored inside the connection pool
- Which object directly communicates with PostgreSQL
- How transactions, commits, and rollbacks work
- What `DeclarativeBase` is
- How all application models share the same `Base`
- What happens from the moment an HTTP request arrives until a database response is returned

---

# 1. Questions We Want to Answer

## Question 1

How does a FastAPI application connect to PostgreSQL using asynchronous SQLAlchemy?

## Question 2

What is an SQLAlchemy `AsyncSession`, and why do we need it?

## Question 3

Does FastAPI automatically create a database session?

## Question 4

Where exactly is the database session created in the code?

## Question 5

How does FastAPI provide the session to an endpoint?

## Question 6

How does the session interact with the SQLAlchemy engine?

## Question 7

What is the SQLAlchemy engine, and why should the application normally have only one engine?

## Question 8

What is a connection pool?

## Question 9

What objects are stored inside the connection pool?

## Question 10

What actually communicates with PostgreSQL?

## Question 11

When is a physical database connection created?

## Question 12

When is a connection returned to the pool?

## Question 13

What is the difference between an engine, a connection, a session, and a session factory?

## Question 14

What is `DeclarativeBase`, and how is it used by models throughout the application?

## Question 15

What happens when multiple users call the FastAPI application concurrently?

## Question 16

What happens when a database operation succeeds or fails?

## Question 17

How should the engine and its connection pool be closed when FastAPI shuts down?

---

# 2. Example Project Structure

A simple project could have the following structure:

```text
project/
│
├── app/
│   ├── __init__.py
│   ├── .env
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
│
└── requirements.txt
```

The responsibilities of these files are:

| File | Responsibility |
|---|---|
| `.env` | Stores the database connection URL |
| `database.py` | Creates the engine, session factory, base class, and database dependency |
| `models.py` | Contains SQLAlchemy ORM models |
| `schemas.py` | Contains Pydantic request and response models |
| `main.py` | Creates the FastAPI application and API endpoints |

---

# 3. Install the Required Packages

```powershell
pip install fastapi uvicorn sqlalchemy asyncpg python-dotenv
```

The packages have the following responsibilities:

| Package | Purpose |
|---|---|
| `fastapi` | Creates the web API |
| `uvicorn` | Runs the ASGI application |
| `sqlalchemy` | Provides ORM, sessions, engines, transactions, and connection pooling |
| `asyncpg` | Asynchronous PostgreSQL database driver |
| `python-dotenv` | Loads environment variables from a `.env` file |

---

# 4. PostgreSQL Connection URL

Create an `.env` file inside the `app` directory:

```dotenv
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/my_database
```

The URL contains several parts:

```text
postgresql+asyncpg://postgres:password@localhost:5432/my_database
```

| Part | Meaning |
|---|---|
| `postgresql` | The database dialect |
| `asyncpg` | The asynchronous database driver |
| `postgres` | PostgreSQL username |
| `password` | PostgreSQL password |
| `localhost` | PostgreSQL server address |
| `5432` | Default PostgreSQL port |
| `my_database` | PostgreSQL database name |

The `+asyncpg` portion is important because the application is using SQLAlchemy's asynchronous engine.

```text
postgresql+asyncpg://
```

tells SQLAlchemy:

> Use PostgreSQL as the database and use `asyncpg` as the asynchronous database driver.

Do not commit a real `.env` file containing passwords to Git.

Add it to `.gitignore`:

```gitignore
.env
```

---

# 5. Complete `database.py`

```python
"""
database.py

This module is responsible for:

1. Loading the database URL.
2. Creating the asynchronous SQLAlchemy engine.
3. Creating the asynchronous session factory.
4. Defining the common declarative Base class.
5. Providing a database session dependency to FastAPI endpoints.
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
# LOAD THE .env FILE
# ---------------------------------------------------------------------------

# __file__ is the current file:
#
#     project/app/database.py
#
# Path(__file__).resolve().parent gives:
#
#     project/app
#
# Adding ".env" produces:
#
#     project/app/.env
ENV_PATH = Path(__file__).resolve().parent / ".env"

# Load variables from app/.env into the process environment.
load_dotenv(dotenv_path=ENV_PATH)

# Retrieve DATABASE_URL from the environment.
DATABASE_URL = os.getenv("DATABASE_URL")

# Stop the application immediately if DATABASE_URL is missing.
#
# This creates a clear error instead of allowing SQLAlchemy to fail later
# with a less understandable message.
if not DATABASE_URL:
    raise RuntimeError(
        f"DATABASE_URL is not configured. Check the file: {ENV_PATH}"
    )


# ---------------------------------------------------------------------------
# CREATE THE ASYNCHRONOUS ENGINE
# ---------------------------------------------------------------------------

# The engine is the central SQLAlchemy object responsible for database
# connectivity.
#
# It stores:
#
# - The database URL
# - The selected SQL dialect
# - The database driver configuration
# - The connection pool
#
# The engine itself is not one permanent database connection.
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,

    # Show generated SQL statements in the terminal.
    # Useful during development, but generally disabled in production.
    echo=True,

    # Check whether a pooled connection is still alive before giving it
    # to the application.
    pool_pre_ping=True,
)


# ---------------------------------------------------------------------------
# CREATE THE SESSION FACTORY
# ---------------------------------------------------------------------------

# async_sessionmaker creates a factory for AsyncSession objects.
#
# This line does not create a session.
#
# A session is created only when AsyncSessionLocal() is called.
AsyncSessionLocal = async_sessionmaker(
    # Every session created by this factory uses this engine.
    bind=engine,

    # Create AsyncSession objects.
    class_=AsyncSession,

    # Keep ORM object attributes available after commit.
    expire_on_commit=False,
)


# ---------------------------------------------------------------------------
# CREATE THE DECLARATIVE BASE
# ---------------------------------------------------------------------------

# Every ORM model in the application should inherit from this Base class.
#
# Base maintains shared SQLAlchemy metadata containing all registered
# table definitions.
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# CREATE THE FASTAPI DATABASE DEPENDENCY
# ---------------------------------------------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Create one AsyncSession for one FastAPI request.

    The session is yielded to the endpoint and closed after the request
    finishes.
    """

    # This is where the AsyncSession object is actually created.
    #
    # Calling AsyncSessionLocal() creates a new session.
    async with AsyncSessionLocal() as session:
        # FastAPI injects this session into an endpoint that declares:
        #
        #     Depends(get_db)
        yield session

    # When execution leaves the async with block, the session is closed.
```

---

# 6. The Complete Object Relationship

The important objects are related like this:

```text
create_async_engine(DATABASE_URL)
              │
              ▼
         AsyncEngine
              │
              │ owns/manages
              ▼
       Connection Pool
              │
              │ contains/manages
              ▼
    Driver-Level Connections
              │
              │ use asyncpg
              ▼
          PostgreSQL
```

The session side looks like this:

```text
async_sessionmaker(bind=engine)
              │
              ▼
     AsyncSessionLocal
       Session Factory
              │
              │ called for each request
              ▼
        AsyncSession
              │
              │ requests database work
              ▼
         AsyncEngine
              │
              ▼
       Connection Pool
              │
              ▼
      Database Connection
              │
              ▼
         PostgreSQL
```

The complete FastAPI request flow is:

```text
Client sends an HTTP request
              │
              ▼
FastAPI matches the endpoint
              │
              ▼
FastAPI sees Depends(get_db)
              │
              ▼
FastAPI calls get_db()
              │
              ▼
AsyncSessionLocal() creates AsyncSession
              │
              ▼
get_db() yields the session
              │
              ▼
FastAPI injects session into endpoint
              │
              ▼
Endpoint asks session to execute SQL
              │
              ▼
Session requests a connection from engine
              │
              ▼
Engine checks its connection pool
              │
              ▼
Pool provides an available connection
              │
              ▼
asyncpg sends SQL to PostgreSQL
              │
              ▼
PostgreSQL executes SQL and returns results
              │
              ▼
Results return through asyncpg and SQLAlchemy
              │
              ▼
Endpoint returns an HTTP response
              │
              ▼
FastAPI resumes get_db()
              │
              ▼
Session closes
              │
              ▼
Connection is returned to the pool
```

---

# 7. What Is an SQLAlchemy Engine?

The engine is the central database connectivity object in SQLAlchemy.

It is created here:

```python
engine = create_async_engine(
    DATABASE_URL,
    echo=True,
    pool_pre_ping=True,
)
```

The engine stores and manages:

- The database URL
- The PostgreSQL dialect
- The `asyncpg` driver integration
- The database connection pool
- SQL execution configuration
- Connection checkout and return behavior

The engine does not represent one specific query.

It also does not represent one specific user request.

It is a long-lived, application-level object.

Normally, one FastAPI application creates one engine for one database configuration.

## Why Should the Engine Be Created Once?

The engine owns the connection pool.

If an engine were created inside every endpoint:

```python
@app.get("/users")
async def get_users():
    engine = create_async_engine(DATABASE_URL)
```

then every request could create:

- A new engine
- A new connection pool
- New database connections
- Additional cleanup requirements

That wastes resources and removes the main benefits of connection pooling.

The correct pattern is:

```python
# Created once when the module is imported.
engine = create_async_engine(DATABASE_URL)
```

Then all request-specific sessions use the same engine:

```python
AsyncSessionLocal = async_sessionmaker(bind=engine)
```

---

# 8. Does Creating the Engine Immediately Connect to PostgreSQL?

Usually, no physical connection is opened merely because this line executes:

```python
engine = create_async_engine(DATABASE_URL)
```

This line primarily creates and configures the engine.

SQLAlchemy generally establishes a database connection lazily.

That means a physical connection is opened when the application performs its first database operation, such as:

```python
async with engine.connect() as connection:
    await connection.exec_driver_sql("SELECT 1")
```

or:

```python
await session.execute(statement)
```

The exact connection lifecycle also depends on the selected pool implementation and database driver.

---

# 9. What Is a Connection Pool?

Creating a physical database connection is not free.

To connect to PostgreSQL, the application may need to:

1. Open a network socket.
2. Contact the PostgreSQL server.
3. Authenticate using a username and password.
4. Negotiate connection settings.
5. Create server-side resources.
6. Prepare the connection for SQL execution.

If every HTTP request opened and destroyed a new physical connection, the application would waste time and database resources.

A connection pool solves this problem.

A connection pool is a manager that keeps a limited number of database connections available for reuse.

Instead of this:

```text
Request 1 → Open connection → Execute query → Destroy connection
Request 2 → Open connection → Execute query → Destroy connection
Request 3 → Open connection → Execute query → Destroy connection
```

the pool allows this:

```text
Create connection
       ↓
Use for Request 1
       ↓
Return to pool
       ↓
Reuse for Request 2
       ↓
Return to pool
       ↓
Reuse for Request 3
```

The connection is normally returned to the pool rather than physically destroyed after every request.

---

# 10. What Is Actually Stored in the Connection Pool?

Conceptually, the pool manages real database-driver connections.

In this application, the low-level asynchronous driver is:

```text
asyncpg
```

Therefore, the lowest-level connection is an `asyncpg` connection to PostgreSQL.

SQLAlchemy wraps and manages these driver-level connections using its own connection and pool abstractions.

A simplified representation is:

```text
SQLAlchemy Connection Pool
    │
    ├── SQLAlchemy-managed connection wrapper
    │       └── asyncpg connection
    │
    ├── SQLAlchemy-managed connection wrapper
    │       └── asyncpg connection
    │
    └── SQLAlchemy-managed connection wrapper
            └── asyncpg connection
```

You normally should not access the raw `asyncpg` connection directly.

SQLAlchemy handles that connection through:

- `AsyncEngine`
- `AsyncConnection`
- `AsyncSession`
- Pool internals
- PostgreSQL dialect logic

---

# 11. What Actually Interacts with PostgreSQL?

At the lowest level, the `asyncpg` driver communicates with PostgreSQL over the network.

However, application code normally does not call `asyncpg` directly.

The application uses:

```python
await session.execute(statement)
```

SQLAlchemy then:

1. Processes the SQLAlchemy statement.
2. Converts it into PostgreSQL-compatible SQL.
3. Acquires a connection from the engine's pool.
4. Passes the operation to the `asyncpg` driver.
5. `asyncpg` sends the SQL to PostgreSQL.
6. PostgreSQL executes the SQL.
7. `asyncpg` receives the result.
8. SQLAlchemy converts the result into SQLAlchemy result objects or ORM objects.

The layers are:

```text
Application code
       ↓
AsyncSession or AsyncConnection
       ↓
SQLAlchemy AsyncEngine
       ↓
SQLAlchemy PostgreSQL dialect
       ↓
asyncpg driver
       ↓
Network socket
       ↓
PostgreSQL server
```

---

# 12. What Is an `AsyncSession`?

An `AsyncSession` is SQLAlchemy's asynchronous unit-of-work object.

It is used to:

- Execute ORM queries
- Load ORM objects
- Add new objects
- Update objects
- Delete objects
- Track object changes
- Flush pending changes
- Commit transactions
- Roll back transactions

Example:

```python
session.add(user)
await session.commit()
```

A session is not the same as a physical database connection.

A session is a higher-level object that manages:

- ORM objects
- Transaction state
- Pending changes
- SQL execution
- Interaction with the engine
- Acquisition and release of database connections

Think of it this way:

```text
Session = your request's workspace for database operations

Connection = the communication channel used to send SQL

Engine = the manager that provides connections

Pool = the reusable collection of database connections
```

---

# 13. Session Is Not the Same as a Connection

This distinction is very important.

## Session

A session manages the application-level database work.

```python
async with AsyncSessionLocal() as session:
    result = await session.execute(statement)
```

It tracks:

- Queried ORM objects
- New ORM objects
- Modified ORM objects
- Deleted ORM objects
- Transaction state

## Connection

A connection represents a checked-out communication channel to the database.

```python
async with engine.connect() as connection:
    await connection.exec_driver_sql("SELECT 1")
```

It is a lower-level SQLAlchemy Core abstraction.

## Main Difference

```text
Session
    ↓
Uses a connection when required
    ↓
Connection comes from the engine's pool
```

A session may exist before it checks out a physical connection.

For example:

```python
async with AsyncSessionLocal() as session:
    # At this point, a session exists.
    # It may not yet have acquired a database connection.

    result = await session.execute(statement)
    # The session now needs database I/O and acquires a connection.
```

---

# 14. What Is `async_sessionmaker`?

This code creates a session factory:

```python
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

A factory is an object that creates other objects.

`AsyncSessionLocal` is not itself a session.

It is used to create sessions.

```python
session = AsyncSessionLocal()
```

The difference is:

```text
AsyncSessionLocal     = Session factory
AsyncSessionLocal()   = New AsyncSession object
```

A simple analogy is:

```python
class Car:
    pass
```

Here:

```text
Car     = class used to create cars
Car()   = one car object
```

Similarly:

```text
AsyncSessionLocal     = factory used to create sessions
AsyncSessionLocal()   = one session
```

---

# 15. Where Exactly Is the Session Created?

The session is created on this line:

```python
async with AsyncSessionLocal() as session:
```

More specifically, this function call creates it:

```python
AsyncSessionLocal()
```

The result is assigned to:

```python
session
```

The complete dependency is:

```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
```

It is incorrect to say that this line creates a session:

```python
AsyncSessionLocal = async_sessionmaker(...)
```

That line creates the factory.

This line creates the actual session:

```python
AsyncSessionLocal()
```

---

# 16. Does FastAPI Automatically Create the Session?

No.

FastAPI does not know how to create an SQLAlchemy session automatically.

You define the session factory:

```python
AsyncSessionLocal = async_sessionmaker(bind=engine)
```

You define how a session should be created and cleaned up:

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

You tell FastAPI to use that dependency:

```python
session: AsyncSession = Depends(get_db)
```

FastAPI then manages when to call your dependency.

Therefore, the responsibilities are:

```text
Your code:
    Defines how to create the session.

FastAPI:
    Calls your dependency at the correct time.

Your dependency:
    Creates and yields the session.

FastAPI:
    Injects the yielded session into the endpoint.

Your dependency:
    Closes the session after the endpoint finishes.
```

---

# 17. How Does FastAPI Provide the Session to an Endpoint?

Consider this endpoint:

```python
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db


DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


@app.get("/users")
async def get_users(session: DatabaseSession):
    ...
```

When a request arrives, FastAPI detects:

```python
Depends(get_db)
```

FastAPI then calls:

```python
get_db()
```

The dependency creates a session:

```python
async with AsyncSessionLocal() as session:
```

The dependency yields it:

```python
yield session
```

FastAPI injects that yielded object into:

```python
session: DatabaseSession
```

The endpoint can then use it:

```python
result = await session.execute(statement)
```

After the endpoint finishes, FastAPI resumes the dependency and exits the `async with` block.

That closes the session.

---

# 18. Why Does `get_db()` Use `yield` Instead of `return`?

Consider this version:

```python
async def get_db():
    session = AsyncSessionLocal()
    return session
```

This returns the session, but it does not define when the session should be closed.

Using `yield` creates setup and cleanup phases:

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

The flow is:

```text
Code before yield
    ↓
Create session
    ↓
yield session to endpoint
    ↓
Endpoint runs
    ↓
Control returns to dependency
    ↓
Exit async with
    ↓
Close session
```

FastAPI treats a dependency containing `yield` similarly to an asynchronous context manager.

The setup happens before `yield`.

The cleanup happens after `yield`.

---

# 19. How Does the Session Interact with the Engine?

The session factory is connected to the engine here:

```python
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

The important part is:

```python
bind=engine
```

It means:

> Sessions created by this factory must use this engine for database operations.

When this executes:

```python
result = await session.execute(statement)
```

the session knows which engine to use because its factory was bound to the engine.

The flow is:

```text
session.execute(statement)
          ↓
Session finds its bound engine
          ↓
Session requests a connection
          ↓
Engine asks its pool for a connection
          ↓
Pool checks out a connection
          ↓
SQL is sent to PostgreSQL
```

---

# 20. Does the Session Permanently Own a Connection?

Not necessarily.

A session and a connection have related but different lifecycles.

A session can be created without immediately checking out a database connection.

```python
async with AsyncSessionLocal() as session:
    # Session exists here.
    # A database connection may not yet have been checked out.
```

When a database operation occurs:

```python
await session.execute(statement)
```

the session needs database access and checks out a connection through the engine.

During a transaction, the session generally continues using the required transaction-associated connection.

When the transaction and session work finish, the connection is returned to the pool.

The exact details can vary depending on:

- Transaction state
- SQLAlchemy configuration
- Explicit connection usage
- Exceptions
- Commits and rollbacks

---

# 21. What Happens During `session.execute()`?

Consider:

```python
result = await session.execute(
    select(User)
)
```

Conceptually, the following steps occur:

1. The endpoint calls `session.execute()`.
2. The session examines the SQLAlchemy statement.
3. The session starts or uses its current transaction.
4. The session asks the bound engine for database access.
5. The engine asks its pool for a connection.
6. The pool provides an available connection.
7. If no connection is available, the pool may open a new one within its configured limits.
8. SQLAlchemy compiles the statement into PostgreSQL SQL.
9. SQLAlchemy gives the SQL and parameters to `asyncpg`.
10. `asyncpg` sends them to PostgreSQL.
11. PostgreSQL executes the statement.
12. PostgreSQL sends rows or status information back.
13. `asyncpg` passes the result to SQLAlchemy.
14. SQLAlchemy constructs a result object.
15. For ORM queries, SQLAlchemy maps rows to Python model objects.
16. The endpoint receives the result.

---

# 22. What Is a Transaction?

A transaction is a group of database operations treated as one logical unit.

A transaction should either:

- Complete successfully
- Fail and undo its incomplete changes

For example:

```python
session.add(order)
session.add(payment)
await session.commit()
```

The intention may be:

```text
Create order
AND
Create payment
```

If one operation fails, the application may need to roll back the transaction so the database does not contain incomplete information.

The main transaction operations are:

```python
await session.commit()
await session.rollback()
```

---

# 23. When Should We Call `commit()`?

Use `commit()` after operations that change database data.

Examples include:

- `INSERT`
- `UPDATE`
- `DELETE`

Example:

```python
user = User(name="Ganesh", email="ganesh@example.com")

session.add(user)
await session.commit()
```

Without `commit()`, the change may not be permanently stored.

A commonly used pattern is:

```python
session.add(user)

await session.commit()
await session.refresh(user)
```

Here:

```python
await session.commit()
```

permanently saves the transaction.

```python
await session.refresh(user)
```

reloads the object from the database, including database-generated values such as:

- Primary keys
- Default column values
- Database-generated timestamps

---

# 24. What Is `flush()`?

`flush()` sends pending changes to the database without completing the transaction.

Example:

```python
user = User(name="Ganesh")

session.add(user)

await session.flush()
```

After `flush()`, SQLAlchemy may have executed the `INSERT`, and database-generated values such as the primary key may become available.

However, the transaction is not yet permanently committed.

```python
await session.commit()
```

is still needed to permanently save the transaction.

The difference is:

```text
flush:
    Send pending SQL to the database.
    Keep the transaction open.

commit:
    Complete and permanently save the transaction.
```

---

# 25. What Happens When an Error Occurs?

Suppose an insert fails:

```python
try:
    session.add(user)
    await session.commit()
except Exception:
    await session.rollback()
    raise
```

`rollback()` returns the transaction to a usable state by undoing uncommitted work.

A more specific application should normally catch database-related exceptions instead of catching every possible exception.

Example:

```python
from sqlalchemy.exc import IntegrityError


try:
    session.add(user)
    await session.commit()
except IntegrityError:
    await session.rollback()
    raise
```

An `IntegrityError` could occur because of:

- Duplicate unique value
- Invalid foreign key
- Missing required database value
- Constraint violation

After a failed flush or commit, a rollback is generally required before reusing that session for further transactional work.

---

# 26. Should `get_db()` Automatically Commit?

Two common designs are possible.

## Design 1: Endpoint or service functions control transactions

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

The endpoint or service explicitly commits:

```python
@app.post("/users")
async def create_user(
    user_data: UserCreate,
    session: DatabaseSession,
):
    user = User(**user_data.model_dump())

    session.add(user)
    await session.commit()
    await session.refresh(user)

    return user
```

Advantages:

- Transaction boundaries are visible.
- The developer knows exactly when data is committed.
- Complex operations can control rollback behavior.

This is often the clearest approach while learning.

## Design 2: Dependency commits automatically

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

Advantages:

- Removes repeated commit code from ordinary write endpoints.
- Read-only operations also pass through the transaction wrapper.

Disadvantages:

- Commit behavior is less visible in the endpoint.
- Read-only endpoints pass through a write-oriented wrapper.
- Complex operations may need explicit transaction boundaries.
- Exceptions raised during the dependency's post-endpoint commit phase need to be handled correctly.

For a clear service-layer design, explicit transaction management is often easier to understand and reason about.

---

# 27. What Does `expire_on_commit=False` Mean?

The session factory contains:

```python
expire_on_commit=False
```

By default, SQLAlchemy may expire ORM object attributes after a commit.

An expired attribute must be loaded from the database again when accessed.

In synchronous SQLAlchemy, the reload may happen implicitly. In asynchronous SQLAlchemy, implicit database I/O is difficult because database I/O must be awaited.

Setting:

```python
expire_on_commit=False
```

keeps already loaded values available after a commit.

Example:

```python
user = User(name="Ganesh")

session.add(user)
await session.commit()

print(user.name)
```

With `expire_on_commit=False`, the already loaded value of `user.name` remains available after the commit.

---

# 28. What Is `DeclarativeBase`?

`DeclarativeBase` is the parent class used to define SQLAlchemy ORM models.

The application defines its own base:

```python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

Models inherit from it:

```python
class User(Base):
    __tablename__ = "users"
```

By inheriting from `Base`, a normal Python class becomes part of SQLAlchemy's declarative ORM mapping system.

SQLAlchemy then understands:

- The class represents a database table.
- Python attributes represent table columns.
- Python objects represent rows.
- Relationships can connect models.

---

# 29. Example ORM Model

Create `models.py`:

```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
```

The conceptual mapping is:

```text
Python                             PostgreSQL
------                             ----------
User class                         users table
User object                        one users row
User.id                            users.id column
User.name                          users.name column
User.email                         users.email column
```

---

# 30. How Is `Base` Used Across the Entire Application?

Only one common `Base` should normally be defined for one group of related application models:

```python
class Base(DeclarativeBase):
    pass
```

Every model imports and inherits from that same object:

```python
from app.database import Base
```

Examples:

```python
class User(Base):
    __tablename__ = "users"
```

```python
class Product(Base):
    __tablename__ = "products"
```

```python
class Order(Base):
    __tablename__ = "orders"
```

All table definitions are collected under:

```python
Base.metadata
```

Conceptually:

```text
Base.metadata
    |
    |-- users table definition
    |-- products table definition
    +-- orders table definition
```

This shared metadata can be used for:

- Table creation
- Migration discovery
- Foreign-key resolution
- Relationship configuration
- SQLAlchemy schema inspection

---

# 31. Does `Base` Create Database Tables?

No. This code:

```python
class Base(DeclarativeBase):
    pass
```

does not create any PostgreSQL tables.

This model also does not immediately create the table:

```python
class User(Base):
    __tablename__ = "users"
```

It only defines table metadata in Python.

For a simple learning project, tables can be created with:

```python
async with engine.begin() as connection:
    await connection.run_sync(Base.metadata.create_all)
```

Example FastAPI lifespan:

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app import models


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()


app = FastAPI(lifespan=lifespan)
```

Importing `models` is important:

```python
from app import models
```

The model classes must be imported before `Base.metadata.create_all()` runs so SQLAlchemy knows about their table definitions.

For production systems, schema migrations should normally be managed with Alembic instead of calling `create_all()` every time the application starts.

---

# 32. What Is `Base.metadata`?

`Base.metadata` is a SQLAlchemy `MetaData` object.

It stores information about registered database tables, including:

- Table names
- Column names
- Column data types
- Primary keys
- Foreign keys
- Unique constraints
- Indexes
- Relationships at the ORM mapping level

For example:

```python
print(Base.metadata.tables.keys())
```

Could produce:

```text
dict_keys(['users', 'products', 'orders'])
```

`Base.metadata` is shared because all models inherit from the same `Base`.

---

# 33. Complete `main.py` for the Current Project

The current [main.py](../app/main.py) module creates the FastAPI application and exposes a home endpoint, a database health endpoint, and a database-session test endpoint:

```python
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="My SQLAlchemy App",
    lifespan=lifespan,
)

DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


@app.get("/")
async def home():
    return {"message": "Advanced SQLAlchemy App Started"}


@app.get("/health")
async def health_check():
    async with engine.connect() as connection:
        await connection.exec_driver_sql("SELECT 1")

    return {
        "status": "healthy",
        "database": "connected",
    }


@app.get("/database-test")
async def database_test(session: DatabaseSession):
    result = await session.execute(text("SELECT 1"))
    value = result.scalar_one()

    return {"database_result": value}
```

`lifespan` disposes the application engine during shutdown. It does not currently create ORM tables because no models or schema migration setup are registered in the current project.

---

# 34. Example `schemas.py`

```python
from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    name: str
    email: EmailStr


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
```

Install email validation support when using `EmailStr`:

```powershell
pip install email-validator
```

---

# 35. Detailed Request Flow for `POST /users`

Consider this request:

```http
POST /users
Content-Type: application/json

{
  "name": "Ganesh",
  "email": "ganesh@example.com"
}
```

The endpoint is:

```python
@app.post("/users")
async def create_user(
    user_data: UserCreate,
    session: DatabaseSession,
):
    user = User(
        name=user_data.name,
        email=user_data.email,
    )

    session.add(user)
    await session.commit()
    await session.refresh(user)

    return user
```

## Step 1: Uvicorn receives the HTTP request

Uvicorn receives the network request and gives it to FastAPI.

```text
Client
  |
  v
Uvicorn
  |
  v
FastAPI
```

## Step 2: FastAPI matches the route

FastAPI finds:

```python
@app.post("/users")
```

## Step 3: FastAPI validates the request body

FastAPI uses:

```python
user_data: UserCreate
```

to validate the JSON request body.

## Step 4: FastAPI resolves dependencies

FastAPI sees:

```python
session: DatabaseSession
```

which contains:

```python
Depends(get_db)
```

## Step 5: FastAPI calls `get_db()`

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

## Step 6: The session is created

This call creates the actual session:

```python
AsyncSessionLocal()
```

## Step 7: The session is injected

The yielded session becomes the endpoint's `session` parameter.

```python
session: DatabaseSession
```

## Step 8: The ORM object is created

```python
user = User(
    name=user_data.name,
    email=user_data.email,
)
```

At this point, this is a Python object. It has not necessarily been inserted into PostgreSQL.

## Step 9: The object is added to the session

```python
session.add(user)
```

The session begins tracking the object as pending.

## Step 10: The transaction is committed

```python
await session.commit()
```

The session:

1. Flushes pending changes.
2. Produces an `INSERT` statement.
3. Requests a connection through the engine.
4. The engine checks out a connection from the pool.
5. SQLAlchemy sends the operation through `asyncpg`.
6. `asyncpg` sends the SQL to PostgreSQL.
7. PostgreSQL inserts the row.
8. The transaction is committed.

## Step 11: The object is refreshed

```python
await session.refresh(user)
```

SQLAlchemy reloads current values so database-generated values are available.

## Step 12: FastAPI serializes the response

FastAPI uses:

```python
response_model=UserResponse
```

to convert the ORM object into JSON.

## Step 13: The endpoint finishes

Control returns to `get_db()` after:

```python
yield session
```

## Step 14: The session closes

Execution leaves:

```python
async with AsyncSessionLocal() as session:
```

The session closes, and database connection resources are released or returned to the pool according to the active transaction state.

---

# 36. What Happens When Multiple Requests Arrive?

Suppose three users call the API at the same time:

```text
Request A
Request B
Request C
```

FastAPI calls `get_db()` separately for each request:

```text
Request A -> Session A
Request B -> Session B
Request C -> Session C
```

All sessions use the same engine:

```text
Session A -+
Session B -+--> Shared AsyncEngine
Session C -+
```

The engine manages the shared connection pool:

```text
Shared AsyncEngine
       |
       v
Connection Pool
  |-- Connection 1
  |-- Connection 2
  +-- Connection 3
```

A possible execution is:

```text
Session A -> Connection 1
Session B -> Connection 2
Session C -> Connection 3
```

When the requests finish:

```text
Connection 1 -> returned to pool
Connection 2 -> returned to pool
Connection 3 -> returned to pool
```

The connections can then be reused by future requests.

---

# 37. Why Must We Not Share One Session Across Requests?

This is incorrect:

```python
global_session = AsyncSessionLocal()


@app.get("/users")
async def get_users():
    result = await global_session.execute(select(User))
    return result.scalars().all()
```

A session contains mutable state, including:

- Current transaction information
- Tracked ORM objects
- Pending changes
- Connection usage
- Rollback state

If concurrent requests share one session, their database work can interfere with each other.

For example:

```text
Request A adds User A
Request B adds User B
Request A commits
```

A shared session could mix transaction state and pending changes in unsafe and unexpected ways.

Use:

```text
One AsyncSession per concurrent request or task
```

Share:

```text
One AsyncEngine and its connection pool across requests
```

Do not share:

```text
One AsyncSession across concurrent requests
```

---

# 38. Default Connection-Pool Behavior

SQLAlchemy's pool can be configured with values such as:

```python
engine = create_async_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
)
```

The exact valid options and behavior depend on the selected SQLAlchemy pool and database configuration.

## `pool_size`

```python
pool_size=5
```

The pool maintains up to five persistent pooled connections under its normal pool size.

## `max_overflow`

```python
max_overflow=10
```

If all five pooled connections are busy, SQLAlchemy can temporarily open up to ten additional overflow connections.

Conceptually:

```text
Normal pooled connections: 5
Temporary overflow:          10
Maximum simultaneous:       15
```

Overflow connections are typically discarded when returned instead of being kept as part of the normal pool size.

## `pool_timeout`

```python
pool_timeout=30
```

If all available and overflow connections are busy, another request may wait up to 30 seconds for a connection before SQLAlchemy raises a pool timeout error.

## `pool_recycle`

```python
pool_recycle=1800
```

Connections older than the configured duration are replaced when checked out.

This can help with network infrastructure or databases that close long-lived connections.

## `pool_pre_ping`

```python
pool_pre_ping=True
```

SQLAlchemy tests a pooled connection before handing it to the application.

If the connection is stale or disconnected, SQLAlchemy replaces it. This improves reliability but adds a small amount of overhead during connection checkout.

---

# 39. Choosing Pool Size

Do not automatically set a very large pool.

PostgreSQL has a finite connection limit, and every application process may have its own pool.

Suppose the application is started with four worker processes:

```powershell
uvicorn app.main:app --workers 4
```

If each worker uses:

```python
pool_size=5
max_overflow=10
```

The theoretical maximum is:

```text
4 workers x (5 + 10) connections = 60 connections
```

This does not include:

- Database administration tools
- Background workers
- Other applications
- Migration processes
- Monitoring tools

Pool sizing must consider:

- PostgreSQL's `max_connections`
- Number of Uvicorn or other ASGI workers
- Number of application instances
- Number of background workers
- Expected query duration
- Expected request concurrency

A production system with many application instances may use PgBouncer to provide an additional database-side connection-pooling layer.

---

# 40. Connection Checkout and Check-In

When the application needs a connection:

```text
Session or AsyncConnection
        |
        v
Requests a connection
        |
        v
Pool checks out a connection
```

When database work finishes:

```text
Connection no longer needed
          |
          v
Transaction is completed or cleaned up
          |
          v
Connection is checked back into the pool
```

Checking in does not usually mean destroying the physical connection.

It generally means:

> Mark this connection as available for another request.

This reuse is the primary purpose of the pool.

---

# 41. What If No Pool Connection Is Available?

Suppose:

```text
pool_size = 5
max_overflow = 10
```

and 15 connections are currently busy.

Another request may wait for another request to return a connection.

If no connection becomes available before `pool_timeout`, SQLAlchemy raises a pool timeout error.

Common reasons include:

- Slow SQL queries
- Long-running transactions
- Sessions not being closed
- Connections not being returned
- Pool configured too small
- Too many application workers
- PostgreSQL performance problems
- Waiting on database locks

The first solution should not always be increasing the pool size.

A large pool cannot fix slow queries or leaked sessions.

---

# 42. Why Use `async with` for the Session?

The dependency uses:

```python
async with AsyncSessionLocal() as session:
    yield session
```

`AsyncSession` is an asynchronous context manager.

It implements the asynchronous context-manager protocol:

```python
__aenter__()
__aexit__()
```

Conceptually:

```python
session = AsyncSessionLocal()

try:
    yield session
finally:
    await session.close()
```

The actual context-manager implementation handles its own lifecycle details, but this simplified version demonstrates the purpose.

The session is closed even when:

- The endpoint succeeds
- The endpoint raises an exception
- A SQL operation fails
- Response processing fails

---

# 43. Why Use `async with` for `engine.connect()`?

The health endpoint uses:

```python
async with engine.connect() as connection:
    await connection.exec_driver_sql("SELECT 1")
```

The flow is:

```text
Enter async with
    |
    v
Obtain connection through engine/pool
    |
    v
Execute SELECT 1
    |
    v
Exit async with
    |
    v
Release connection back to pool
```

Without a context manager, the code would need explicit cleanup:

```python
connection = await engine.connect()
try:
    await connection.exec_driver_sql("SELECT 1")
finally:
    await connection.close()
```

The `async with` version is clearer and safer.

---

# 44. Session Versus Engine Connection in Endpoints

## Use a session for normal ORM operations

```python
@app.get("/users")
async def get_users(session: DatabaseSession):
    result = await session.execute(select(User))
    return result.scalars().all()
```

Use a session when working with:

- ORM models
- Application CRUD
- Transactions involving model objects
- Relationships
- The SQLAlchemy identity map

## Use an engine connection for low-level operations

```python
@app.get("/health")
async def health_check():
    async with engine.connect() as connection:
        await connection.exec_driver_sql("SELECT 1")
```

Use a direct connection for:

- Health checks
- Certain raw SQL operations
- SQLAlchemy Core operations
- Schema-level commands
- Database administration tasks

For normal application code, the session is usually the preferred interface.

---

# 45. What Is the Session Identity Map?

A session maintains an identity map.

The identity map helps ensure that one database row corresponds to one Python object within that session.

For example:

```python
user1 = await session.get(User, 1)
user2 = await session.get(User, 1)

print(user1 is user2)
```

Within one session, this prints:

```text
True
```

The session recognizes that both references refer to the same database identity:

```text
User table
Primary key = 1
```

This allows SQLAlchemy to:

- Track object changes
- Avoid unnecessary duplicate ORM objects
- Coordinate updates
- Maintain object identity during a unit of work

Different sessions can contain different Python objects representing the same database row.

---

# 46. What Happens When an ORM Object Is Modified?

Suppose:

```python
user = await session.get(User, 1)

user.name = "Ganesh Devara"

await session.commit()
```

The sequence is:

1. The session loads `User` with ID `1`.
2. The object is stored in the session's identity map.
3. The Python attribute changes.
4. SQLAlchemy detects that the object is dirty.
5. During flush or commit, SQLAlchemy creates an `UPDATE`.
6. The session uses the engine.
7. The engine provides a pooled connection.
8. PostgreSQL executes the `UPDATE`.
9. The transaction commits.

You generally do not need to manually write the SQL:

```sql
UPDATE users
SET name = 'Ganesh Devara'
WHERE id = 1;
```

SQLAlchemy generates parameterized SQL based on the model and tracked changes.

---

# 47. Engine Shutdown and `dispose()`

When FastAPI shuts down, close the engine's pool:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()
```

`engine.dispose()` tells SQLAlchemy to dispose of the current connection pool and close its pooled connections.

This is useful during:

- Application shutdown
- Test cleanup
- Database reconnection scenarios
- Process lifecycle management

Do not call:

```python
await engine.dispose()
```

after every request.

The engine and its pool are intended to be shared and reused for the application's lifetime.

---

# 48. Common Misunderstandings

## Misunderstanding 1

> The engine is one database connection.

**Correction:** The engine manages database connectivity and owns the connection pool. It is not simply one connection.

## Misunderstanding 2

> The session is the same as a database connection.

**Correction:** The session is a unit-of-work and ORM-management object. It acquires a connection through the engine when required.

## Misunderstanding 3

> `async_sessionmaker()` immediately creates a session.

**Correction:** It creates a factory. The actual session is created when called:

```python
AsyncSessionLocal()
```

## Misunderstanding 4

> FastAPI automatically knows how to create SQLAlchemy sessions.

**Correction:** Your dependency defines how the session is created. FastAPI calls the dependency and injects the yielded session.

## Misunderstanding 5

> Closing a session always destroys the physical PostgreSQL connection.

**Correction:** Closing the session normally releases its database resources. The underlying connection is commonly returned to the pool for reuse.

## Misunderstanding 6

> A global session improves performance.

**Correction:** A global session is unsafe for concurrent requests. Share the engine, not the session.

## Misunderstanding 7

> `Base` creates tables automatically.

**Correction:** `Base` gathers model metadata. Table creation requires migrations or an explicit call such as `Base.metadata.create_all()`.

## Misunderstanding 8

> `session.add()` immediately inserts the row.

**Correction:** `session.add()` registers the object with the session. SQL is normally sent during flush or commit.

## Misunderstanding 9

> `async` makes every database operation faster.

**Correction:** Async allows the event loop to work on other tasks while waiting for database I/O. It does not make PostgreSQL execute an individual SQL query faster.

---

# 49. Recommended Application Pattern

```text
Application lifetime
    +-- One AsyncEngine per database configuration
    |       +-- One connection pool per engine/process
    |
Request lifetime
    +-- One AsyncSession per request
            +-- One transaction or clearly defined transaction sequence

Database operation
    +-- Connection checked out when needed
            +-- Returned to pool after use
```

In code:

```python
# Application-level engine
engine = create_async_engine(DATABASE_URL)

# Application-level session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
)

# Request-level session
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

---

# 50. Final Mental Model

The easiest way to remember the architecture is:

## FastAPI

FastAPI handles HTTP requests and dependency injection.

```text
FastAPI asks:
"What dependencies does this endpoint need?"
```

## `get_db()`

`get_db()` defines the lifecycle of the request's database session.

```text
get_db() says:
"Create one session, give it to the endpoint, and close it afterward."
```

## `AsyncSessionLocal`

`AsyncSessionLocal` is the factory that creates sessions.

```text
AsyncSessionLocal says:
"I know how to create an AsyncSession connected to this engine."
```

## `AsyncSession`

The session manages one request's ORM work and transaction state.

```text
Session says:
"Track these objects and execute this database work as one unit."
```

## `AsyncEngine`

The engine manages access to the database and owns the pool.

```text
Engine says:
"I know which database dialect, driver, and pool to use."
```

## Connection pool

The pool manages reusable database connections.

```text
Pool says:
"Give me an available connection. Return it when finished."
```

## `asyncpg`

`asyncpg` performs the low-level asynchronous PostgreSQL communication.

```text
asyncpg says:
"I will send this SQL over the network to PostgreSQL."
```

## PostgreSQL

PostgreSQL executes SQL, manages data, applies constraints, and returns results.

```text
PostgreSQL says:
"I will execute the SQL and return the result."
```

---

# 51. Final End-to-End Summary

```text
1. Uvicorn receives an HTTP request.
2. FastAPI selects the endpoint.
3. FastAPI discovers Depends(get_db).
4. FastAPI calls get_db().
5. AsyncSessionLocal() creates an AsyncSession.
6. get_db() yields the session.
7. FastAPI injects the session into the endpoint.
8. The endpoint creates or queries ORM objects.
9. The session tracks the ORM objects and transaction state.
10. When SQL must execute, the session uses its bound engine.
11. The engine asks the connection pool for a connection.
12. The pool returns an existing connection or creates a new one within its configured limits.
13. SQLAlchemy compiles the statement for PostgreSQL.
14. asyncpg sends SQL and parameters to PostgreSQL.
15. PostgreSQL executes the SQL.
16. PostgreSQL returns rows or operation status.
17. asyncpg returns the result to SQLAlchemy.
18. SQLAlchemy converts rows to result values or ORM objects.
19. The endpoint returns data to FastAPI.
20. FastAPI serializes the response.
21. FastAPI resumes the get_db() dependency.
22. The async with block exits.
23. The session closes.
24. Database connection resources are returned to the pool.
25. The pooled connection can be reused by another request.
26. When the application shuts down, engine.dispose() closes the engine's pooled connections.
```

The key relationship is:

```text
FastAPI does not communicate directly with PostgreSQL.

FastAPI
    |
    v
Database dependency
    |
    v
AsyncSession
    |
    v
AsyncEngine
    |
    v
Connection pool
    |
    v
SQLAlchemy/asyncpg connection
    |
    v
PostgreSQL
```

The most important lifetime rule is:

```text
Share the engine across requests.

Create a separate session for each concurrent request.

Let the engine reuse database connections through its connection pool.
```