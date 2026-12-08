# SQLAlchemy: Session vs. Connection

This guide explains the difference between a database **connection** and an SQLAlchemy **session**, why both exist, and which one to use in a FastAPI application.

The original technical guide is [database_connection.md](./database_connection.md). The implementation examples come from [database.py](../app/database.py) and [main.py](../app/main.py).

---

## The short interview answer

> A database connection is the actual transport link between the application and PostgreSQL. A session is a higher-level unit-of-work and ORM object that uses an engine and a connection to execute SQL and track Python objects. The engine owns the connection pool, the session belongs to one request or task, and a pooled connection is checked out only while database work requires it.

This distinction is important because sharing an entire session across concurrent requests can mix transactions and pending ORM changes, while sharing the engine and connection pool is safe and efficient.

---

## One-sentence comparison

| Object | Main responsibility |
|---|---|
| **Connection** | Carries SQL and results between SQLAlchemy/`asyncpg` and PostgreSQL |
| **Session** | Tracks ORM objects and manages one logical unit of work, including flush, commit, and rollback |
| **Engine** | Creates, configures, and manages reusable pooled connections |
| **Session factory** | Creates new `AsyncSession` instances |

They are not interchangeable.

---

## What is a database connection?

A database connection is a live communication resource.

Conceptually, it is the PostgreSQL network connection established through the configured driver:

```text
Python application
        |
        v
SQLAlchemy / asyncpg
        |
        v
Network socket
        |
        v
PostgreSQL
```

In this project, the driver is `asyncpg`, selected by this database URL:

```text
postgresql+asyncpg://
```

A connection is responsible for:

- Communicating with PostgreSQL
- Sending SQL text and parameters
- Returning rows or operation status
- Hosting the database protocol and network state
- Participating in one database transaction at a time

Opening a physical PostgreSQL connection is relatively expensive because it may involve:

- Opening a network socket
- Authenticating the username and password
- Negotiating connection settings
- Creating server-side connection state

That is why applications reuse connections through a connection pool.

### What an SQLAlchemy connection is

An `AsyncConnection` is SQLAlchemy's object representing a checked-out database connection:

```python
async with engine.connect() as connection:
    await connection.exec_driver_sql("SELECT 1")
```

This connection is used directly for:

- Health checks
- Raw SQL
- SQLAlchemy Core operations
- Schema-level operations
- Database administration tasks

The health endpoint in [main.py](../app/main.py) uses this pattern.

---

## What is an SQLAlchemy session?

An `AsyncSession` is a higher-level application object.

It does not directly implement the network protocol. Instead, it uses a bound `AsyncEngine`, obtains a connection when needed, and manages the SQLAlchemy unit of work.

An `AsyncSession` is responsible for:

- Tracking loaded ORM objects
- Registering new objects with `session.add()`
- Detecting changed and deleted ORM objects
- Executing ORM queries and SQLAlchemy statements
- Flushing pending changes
- Starting and managing transaction state
- Committing or rolling back work
- Maintaining an identity map

The session factory in [database.py](../app/database.py) is:

```python
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

Calling `AsyncSessionLocal()` creates a new session.

Creating the factory does not create a session.

---

## What is the identity map?

The identity map is the session's mapping from a database identity to a Python ORM object.

For example:

```python
user1 = await session.get(User, 1)
user2 = await session.get(User, 1)

print(user1 is user2)
```

Within the same session, both variables usually refer to the same Python object.

Different sessions may hold different Python objects for the same PostgreSQL row.

The identity map is another reason a session represents application-level state and should not be shared across concurrent requests.

---

## How a session obtains a connection

A session is normally not permanently attached to one physical database connection.

Conceptually:

```text
AsyncSession
      |
      | uses SQLAlchemy statements
      v
AsyncEngine
      |
      | checks out a connection
      v
Connection pool
      |
      v
asyncpg connection
      |
      v
PostgreSQL
```

If the session only tracks pending objects and has not executed SQL, it may not hold a connection.

When SQL is executed or a transaction begins, the session asks the engine for a connection. The connection may be returned or reused according to the session's transaction and connection state.

Closing the session normally releases database resources and allows the pool to reuse the underlying connection. It does not always mean the physical PostgreSQL connection is destroyed.

---

## When to use a session

Use `AsyncSession` for normal application ORM work:

```python
@app.get("/users")
async def get_users(session: DatabaseSession):
    result = await session.execute(select(User))
    return result.scalars().all()
```

Use a session for:

- Creating ORM objects
- Reading ORM objects
- Updating ORM objects
- Deleting ORM objects
- CRUD APIs
- Transactions involving multiple related operations
- Identity-map behavior
- Relationship loading

For example:

```python
user = User(name="Ganesh", email="ganesh@example.com")
session.add(user)

await session.commit()
await session.refresh(user)
```

The session registers and tracks the object. The commit causes the pending SQL, such as an `INSERT`, to be flushed and sent.

---

## When to use a connection

Use an engine connection for low-level database work:

```python
async with engine.connect() as connection:
    await connection.exec_driver_sql("SELECT 1")
```

Use a direct connection for:

- Health checks
- Simple raw SQL
- SQLAlchemy Core queries
- Schema operations
- Database-level administration

Do not use a direct connection to replace normal ORM sessions when the application is adding, updating, or tracking model objects.

---

## Session lifecycle in this project

[database.py](../app/database.py) exposes a request dependency:

```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
```

The lifecycle is:

```text
Application starts
        |
        v
One AsyncEngine is created
        |
        v
The engine creates/manages a connection pool
        |
        v
Each HTTP request calls get_db()
        |
        v
A separate AsyncSession is created
        |
        v
The session is injected into the endpoint
        |
        v
The endpoint commits or reads as needed
        |
        v
The session closes
        |
        v
The underlying connection is returned for reuse
```

The engine lives for the application lifetime. The session lives for the request lifetime.

---

## How one request uses both objects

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

For this request:

1. FastAPI calls `get_db()`.
2. `AsyncSessionLocal()` creates an `AsyncSession`.
3. FastAPI injects the session into the endpoint.
4. The endpoint creates a Python `User` object.
5. `session.add()` registers it with the unit of work.
6. `session.commit()` flushes the pending operation.
7. The session uses the bound engine.
8. The engine checks out a connection from the pool.
9. SQLAlchemy sends SQL through `asyncpg`.
10. PostgreSQL creates the row and returns generated values.
11. The response is returned.
12. The session closes.
13. The pooled connection becomes available for reuse.

The session controls the unit of work. The connection carries the SQL.

---

## Why the two objects are separate

It is possible for SQLAlchemy to use an engine internally without exposing an ORM session. It is also possible for an ORM session to exist for a request before it currently holds a database connection.

The separation exists because they solve different problems:

### Connection

**Problem:** communicating efficiently with a database server

**Solution:** reuse physical network connections through a pool

### Session

**Problem:** coordinating application objects and a logical transaction

**Solution:** track objects, flush changes, and provide unit-of-work behavior

Combining all of these concerns into one global object would cause:

- Unsafe sharing across concurrent requests
- Intermixed transaction state
- Mismatched pending object changes
- Difficult rollback behavior
- One request blocking or affecting another

---

## Session versus connection in concurrency

Suppose three requests arrive concurrently:

```text
Request A -> Session A -> Connection 1
Request B -> Session B -> Connection 2
Request C -> Session C -> Connection 3
```

The requests have three separate sessions because each request has mutable ORM and transaction state.

They can share one application engine and therefore one connection pool.

When a request finishes:

```text
Session closes
Connection is checked back into the pool
```

The physical connection can be reused, but the session is not reused.

---

## Why not share a session?

This pattern is unsafe:

```python
global_session = AsyncSessionLocal()


@app.get("/users")
async def get_users():
    result = await global_session.execute(select(User))
    return result.scalars().all()
```

A session contains mutable state:

- Transaction state
- Identity map
- Pending changes
- Loaded and tracked objects
- Connection usage
- Rollback state

Concurrent requests sharing that state can mix transactions and ORM objects in unexpected ways.

Use:

```text
One AsyncSession per concurrent request or task
```

Share:

```text
One AsyncEngine and its connection pool
```

Never interpret this as one session per SQL statement. A session can execute several statements within one clearly defined unit of work.

---

## Why not create an engine for every request?

This pattern wastes resources:

```python
@app.get("/users")
async def get_users():
    engine = create_async_engine(DATABASE_URL)
```

Each engine owns or manages connection resources and would create additional pools and cleanup work.

The correct project pattern is:

```python
# Application-level: shared across requests
engine = create_async_engine(DATABASE_URL)

# Application-level: creates one session per request
AsyncSessionLocal = async_sessionmaker(bind=engine)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

---

## Commit, flush, rollback, and connection return

These operations belong to the session unit of work:

| Operation | Meaning |
|---|---|
| `flush()` | Sends pending SQL without completing the transaction |
| `commit()` | Flushes pending changes and completes the transaction |
| `rollback()` | Cancels uncommitted work and restores the session to a usable transaction state |
| `close()` | Ends the session lifecycle and releases its session resources |

The connection can remain in the pool after the session closes.

The pool also exists independently from the session: a session ends, but the engine and pool remain application resources until engine disposal.

Example cleanup:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()
```

`engine.dispose()` closes the engine's pooled connection resources during application shutdown.

---

## Comparison table

| Question | Database connection | SQLAlchemy session |
|---|---|---|
| What is it? | Communication channel to PostgreSQL | ORM/unit-of-work management object |
| Is it low-level or high-level? | Low-level | High-level |
| Is it created by? | Engine/driver pool | Session factory |
| Is it reused? | Yes, through a connection pool | No, sessions should be request/task-specific |
| Tracks ORM objects? | No | Yes |
| Has identity map? | No | Yes |
| Manages transaction? | It participates in database transactions | It exposes commit, rollback, and flush |
| Sends SQL directly? | Yes | It compiles ORM/SQLAlchemy operations and uses a connection |
| Shared across requests? | Yes, through the pool | No |
| Best for normal ORM CRUD? | Usually no | Yes |
| Best for health checks/raw SQL? | Yes | Session can also execute SQL, but direct connection is appropriate for simple checks |
| Lifetime | Checked out for database work, then returned to pool | One request or clearly bounded operation/task |

---

## Complete object relationship

```text
Application
    |
    | creates once
    v
AsyncEngine
    |
    | owns
    v
Connection Pool
    |
    | contains reusable
    v
asyncpg PostgreSQL Connections
    |
    v
PostgreSQL

FastAPI Request
    |
    | get_db()
    v
AsyncSession
    |
    | unit-of-work and ORM state
    v
AsyncEngine
    |
    | checkout
    v
Pooled Connection
```

---

## Common interview questions

### Is a session a database connection?

No.

An `AsyncSession` is an ORM and transaction-management object. It requests a connection through the engine only when database work is needed.

### Does closing a session always close the physical connection?

No. It usually releases session resources and returns the database connection to the pool for reuse. `engine.dispose()` is used to close pooled connection resources when the application shuts down.

### Should we create a connection or a session per request?

- Create a session per request or task.
- Share the engine and connection pool.
- Check out a physical connection only when needed.

### Can a session execute raw SQL?

Yes. SQLAlchemy sessions can execute SQLAlchemy text, Core, and ORM statements:

```python
await session.execute(text("SELECT 1"))
```

This does not change the session's higher-level unit-of-work role.

### Can a connection track Python ORM objects?

No. An SQLAlchemy connection is mainly an execution interface. ORM object tracking belongs to the session.

### Can multiple sessions use the same engine?

Yes. This is normal. The engine and pool are shared, but every concurrent request should receive a separate session.

### Can multiple sessions use the same connection?

No, not safely at the same time. SQLAlchemy checks out a connection and makes it available to one active database workflow. The pool gives another session a different connection or waits when all connections are busy.

### Is the physical connection always open after the engine is created?

No. SQLAlchemy engines normally open physical connections lazily when the first operation needs one.

### What is the best mental model?

Use this phrase:

> The session decides **what database work belongs together**. The connection carries that work to PostgreSQL. The pool reuses connections. The engine manages the pool.
