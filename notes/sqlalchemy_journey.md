# **SQLAlchemy – Complete Learning Checklist**

For working with **FastAPI + SQLAlchemy AsyncSession**, you should understand the following concepts in order.

I've divided them into topics so you can use this as a learning roadmap and tick them off as you learn.

## **1. Basic SQLAlchemy query methods**

These are the most important methods to understand first.

| Method       | Purpose                                                 |
| ------------ | ------------------------------------------------------- |
| `select()`   | Build a SELECT query                                    |
| `insert()`   | Build an INSERT query                                   |
| `update()`   | Build an UPDATE query                                   |
| `delete()`   | Build a DELETE query                                    |
| `execute()`  | Execute a SQL statement and return rows                 |
| `scalars()`  | Execute and return first selected element from each row |
| `scalar()`   | Execute and return the first scalar value               |
| `commit()`   | Save transaction changes permanently                    |
| `rollback()` | Undo uncommitted transaction changes                    |
| `flush()`    | Send pending changes to DB without committing           |
| `refresh()`  | Reload an ORM object from the database                  |
| `close()`    | Close the session                                       |

## **2. Filtering and conditions**

| Method / Operator | Purpose                                     |
| ----------------- | ------------------------------------------- |
| `where()`         | Filter records                              |
| `filter()`        | ORM-style filtering                         |
| `filter_by()`     | Filter using keyword arguments              |
| `and_()`          | Combine conditions using AND                |
| `or_()`           | Combine conditions using OR                 |
| `not_()`          | Negate a condition                          |
| `==`              | Equal                                       |
| `!=`              | Not equal                                   |
| `>` / `<`         | Greater than / less than                    |
| `>=` / `<=`       | Greater/less than or equal                  |
| `in_()`           | Match values in a list                      |
| `not_in()`        | Exclude values in a list                    |
| `between()`       | Match a range                               |
| `like()`          | Pattern matching                            |
| `ilike()`         | Case-insensitive pattern matching           |
| `is_()`           | Check NULL or boolean values                |
| `is_not()`        | Check NOT NULL or boolean values            |
| `startswith()`    | Match starting characters                   |
| `endswith()`      | Match ending characters                     |
| `contains()`      | Match contained text or collection elements |
| `exists()`        | Check whether matching records exist        |

## **3. Sorting and pagination**

| Method       | Purpose                    |
| ------------ | -------------------------- |
| `order_by()` | Sort records               |
| `asc()`      | Ascending order            |
| `desc()`     | Descending order           |
| `limit()`    | Restrict number of records |
| `offset()`   | Skip records               |
| `distinct()` | Remove duplicate results   |

## **4. Result extraction methods**

Understand these carefully because they are frequently used with `execute()` and `scalars()`.

| Method                 | Purpose                                    |
| ---------------------- | ------------------------------------------ |
| `all()`                | Get all results as a list                  |
| `first()`              | Get first result or None                   |
| `one()`                | Expect exactly one result                  |
| `one_or_none()`        | Expect zero or one result                  |
| `scalar()`             | Get first column of first row              |
| `scalar_one()`         | Expect exactly one scalar result           |
| `scalar_one_or_none()` | Expect zero or one scalar result           |
| `fetchall()`           | Fetch all rows                             |
| `fetchone()`           | Fetch one row                              |
| `mappings()`           | Return dictionary-like row mappings        |
| `unique()`             | Remove duplicate ORM entities from results |
| `partitions()`         | Iterate over results in batches            |

## **5. Joins and relationships**

Very important when working with multiple tables.

| Method             | Purpose                                             |
| ------------------ | --------------------------------------------------- |
| `join()`           | INNER JOIN                                          |
| `outerjoin()`      | LEFT OUTER JOIN                                     |
| `select_from()`    | Specify starting table                              |
| `aliased()`        | Create an alias for a table/model                   |
| `relationship()`   | Define relationships between ORM models             |
| `back_populates`   | Connect relationships on both models                |
| `backref`          | Automatically create reverse relationship           |
| `joinedload()`     | Load related data using JOIN                        |
| `selectinload()`   | Load related data using a separate IN query         |
| `subqueryload()`   | Load related data using a subquery                  |
| `contains_eager()` | Tell SQLAlchemy a JOIN already loads a relationship |

Also learn these relationship types:

- One-to-One
- One-to-Many
- Many-to-One
- Many-to-Many
- Foreign Key
- Primary Key
- Composite Primary Key

## **6. Aggregate functions and grouping**

Used when you need counts, totals, averages, etc.

| Method         | Purpose                            |
| -------------- | ---------------------------------- |
| `func.count()` | Count records                      |
| `func.sum()`   | Calculate sum                      |
| `func.avg()`   | Calculate average                  |
| `func.min()`   | Find minimum                       |
| `func.max()`   | Find maximum                       |
| `group_by()`   | Group records                      |
| `having()`     | Filter grouped results             |
| `case()`       | Conditional SQL logic              |
| `label()`      | Give an alias to a selected column |

## **7. Insert, Update and Delete operations**

Understand both SQLAlchemy Core statements and ORM object operations.

| Method              | Purpose                                 |
| ------------------- | --------------------------------------- |
| `add()`             | Add one ORM object to session           |
| `add_all()`         | Add multiple ORM objects                |
| `delete()`          | Construct DELETE statement              |
| `merge()`           | Merge object state into session         |
| `execute(insert())` | Execute INSERT statement                |
| `execute(update())` | Execute UPDATE statement                |
| `execute(delete())` | Execute DELETE statement                |
| `values()`          | Specify values for INSERT/UPDATE        |
| `returning()`       | Return affected or inserted data        |
| `rowcount`          | Number of affected rows where supported |

Important distinction:

```
# ORM approachdb.add(user)# Statement approachawait db.execute(    update(User).where(User.id == 1).values(name="Rahul"))
```

## **8. SQLAlchemy ORM model concepts**

These are essential for defining database tables.

| Concept                | Purpose                                 |
| ---------------------- | --------------------------------------- |
| `DeclarativeBase`      | Base class for ORM models               |
| `Mapped[]`             | Type annotation for mapped attributes   |
| `mapped_column()`      | Define database columns                 |
| `Column()`             | Traditional column definition           |
| `ForeignKey()`         | Define foreign key                      |
| `PrimaryKeyConstraint` | Define primary key constraint           |
| `UniqueConstraint`     | Enforce unique values                   |
| `CheckConstraint`      | Enforce database conditions             |
| `Index()`              | Improve query performance               |
| `Enum()`               | Define enum column                      |
| `Text`                 | Store longer text                       |
| `String`               | Store strings                           |
| `Integer`              | Store integers                          |
| `Boolean`              | Store true/false                        |
| `DateTime`             | Store date and time                     |
| `Date`                 | Store dates                             |
| `JSON`                 | Store JSON data                         |
| `nullable`             | Allow or disallow NULL                  |
| `default`              | Python-side default                     |
| `server_default`       | Database-side default                   |
| `ondelete`             | Configure foreign-key deletion behavior |
| `onupdate`             | Configure update behavior               |

## **9. AsyncSession and database connection**

Since you are using `await db.scalars()`, you should understand asynchronous database operations.

| Concept                 | Purpose                                          |
| ----------------------- | ------------------------------------------------ |
| `create_async_engine()` | Create async database engine                     |
| `async_sessionmaker()`  | Create asynchronous session factory              |
| `AsyncSession`          | Work with the database asynchronously            |
| `async with`            | Manage session lifecycle                         |
| `await`                 | Wait for asynchronous operations                 |
| `Depends()`             | Inject database session into FastAPI             |
| `get_db()`              | Provide database session                         |
| `engine.begin()`        | Manage a transaction                             |
| `pool_size`             | Configure connection pool size                   |
| `max_overflow`          | Configure additional connections                 |
| `pool_pre_ping`         | Check connections before use                     |
| `dispose()`             | Close engine connections and dispose of the pool |

## **10. Transactions and session management**

| Concept          | Purpose                                                              |
| ---------------- | -------------------------------------------------------------------- |
| Transaction      | Group database operations                                            |
| `commit()`       | Commit transaction                                                   |
| `rollback()`     | Roll back transaction                                                |
| `flush()`        | Send pending SQL statements                                          |
| `refresh()`      | Reload object state                                                  |
| `expire()`       | Mark object attributes as expired                                    |
| `expire_all()`   | Expire all session objects                                           |
| `begin()`        | Start transaction                                                    |
| `begin_nested()` | Start nested transaction/savepoint                                   |
| `autoflush`      | Automatically flush before certain queries                           |
| `autocommit`     | Understand why this legacy behavior is not used in modern SQLAlchemy |

## **11. Advanced query concepts**

These will help you in real-world projects and interviews.

| Concept / Method    | Purpose                                           |
| ------------------- | ------------------------------------------------- |
| `union()`           | Combine SELECT results                            |
| `union_all()`       | Combine results without removing duplicates       |
| `intersect()`       | Find common results                               |
| `except_()`         | Find results present in one query but not another |
| `exists()`          | Check record existence                            |
| `scalar_subquery()` | Use a scalar subquery                             |
| `subquery()`        | Create a subquery                                 |
| `cte()`             | Create a Common Table Expression                  |
| `text()`            | Execute raw SQL                                   |
| `bindparam()`       | Use bound parameters                              |
| `case()`            | SQL CASE expression                               |
| `over()`            | Window functions                                  |
| `row_number()`      | Assign row numbers                                |
| `rank()`            | Calculate ranking                                 |
| `func`              | Access SQL functions                              |

## **12. Performance and optimization**

| Concept              | Purpose                                          |
| -------------------- | ------------------------------------------------ |
| N+1 problem          | Understand repeated database queries             |
| Eager loading        | Load related data efficiently                    |
| Lazy loading         | Load related data when accessed                  |
| `joinedload()`       | Avoid additional relationship queries using JOIN |
| `selectinload()`     | Efficiently load collections                     |
| Indexing             | Speed up filtering and sorting                   |
| Query execution plan | Understand database query performance            |
| Connection pooling   | Reuse database connections                       |
| Bulk insert          | Insert many records efficiently                  |
| Bulk update          | Update many records efficiently                  |
| Pagination           | Retrieve records in smaller batches              |
| Streaming results    | Process large query results incrementally        |

## **13. FastAPI + Pydantic integration**

SQLAlchemy handles database operations, while Pydantic handles API request/response validation.

| Concept                | Purpose                                  |
| ---------------------- | ---------------------------------------- |
| Pydantic `BaseModel`   | Define API schemas                       |
| `model_config`         | Configure Pydantic model                 |
| `from_attributes=True` | Convert ORM objects into Pydantic models |
| `response_model`       | Define API response structure            |
| Request schema         | Validate incoming data                   |
| Response schema        | Control outgoing data                    |
| `model_dump()`         | Convert Pydantic model to dictionary     |
| `model_validate()`     | Validate and create Pydantic model       |
| `Optional`             | Allow optional values                    |
| `Annotated`            | Attach metadata to type annotations      |

## **14. Alembic – Database migrations**

| Concept / Command         | Purpose                                   |
| ------------------------- | ----------------------------------------- |
| Alembic                   | Database migration tool                   |
| `alembic init`            | Initialize migrations                     |
| `revision --autogenerate` | Generate migration based on model changes |
| `upgrade head`            | Apply migrations                          |
| `downgrade`               | Revert migrations                         |
| `revision`                | Create migration file                     |
| `env.py`                  | Migration environment configuration       |
| `alembic_version`         | Track applied migration version           |

## **My recommended learning priority**

You don't need to master everything at once. Follow this order:

**Phase 1 – Must know**

Highest priority

0/13 completed

0%

**Basic queries**

select(), execute(), scalars()

all(), first(), one(), scalar()

where(), filter(), filter_by()

order_by(), asc(), desc()

limit(), offset()

**CRUD**

add(), add_all()

insert(), update(), delete()

commit(), rollback(), flush()

refresh()

**Models**

Mapped, mapped_column

PrimaryKey, ForeignKey

nullable, default, server_default

relationship(), back_populates

**Phase 2 – Intermediate**

- Joins and relationships
- Aggregate functions
- Grouping and filtering
- AsyncSession and connection pooling
- Transactions
- Pydantic integration
- Eager loading

**Phase 3 – Advanced**

- Subqueries and CTEs
- Window functions
- Bulk operations
- Query optimization
- N+1 problem
- Alembic migrations
- Connection pool optimization

**My suggestion:** Since you are building FastAPI applications, focus heavily on Phases 1 and 2 first. You should be able to write CRUD APIs, pagination, filtering, sorting, joins, and relationships without referring to documentation.

One particularly important thing: understand the difference between `execute()`, `scalars()`, `scalar()`, `all()`, `first()`, and `one_or_none()`. These are frequently confused, even by developers who already use SQLAlchemy.

## **Important concepts to add to the journey**

The method list is useful, but becoming confident with SQLAlchemy also means understanding what happens around those methods. Add these topics to your study sessions:

### **Start here: the SQLAlchemy 2.x mental model**

- **Engine, connection, and session:** The engine manages a connection pool; a connection carries SQL to the database; a session manages ORM identity and a unit of work. They are related, but they are not interchangeable.
- **Build versus run:** `select(User)` constructs a statement. `session.execute(statement)` or `session.scalars(statement)` sends it to the database.
- **Rows versus entities versus scalar values:** `execute(select(User))` returns rows; `scalars(select(User))` extracts the selected `User` from each row; `scalar()` extracts one column from the first row.
- **SQLAlchemy 2.x style:** Prefer `select(Model)` with `Session.execute()` or `Session.scalars()`. `Session.query()` is the older ORM query interface. `filter()` and `filter_by()` are still useful to recognize, but `where()` is the standard method on modern `select()` statements.
- **Cardinality is a contract:** `first()` allows zero or more rows and returns one or `None`; `one()` requires exactly one row; `one_or_none()` allows zero or one and raises if there are multiple. Choose based on the rule your application needs.

### **Transactions and the unit of work**

- **Pending, flushed, and committed are different states:** `add()` marks an ORM object for insertion; `flush()` sends pending SQL inside the current transaction; `commit()` makes the transaction durable.
- **Rollback after errors:** A failed flush leaves the session transaction in a failed state. Call `rollback()` before reusing the session, or close it and start a new one.
- **Autoflush and identity map:** A query may flush pending changes first. A session also keeps one in-memory ORM object per database identity; that does not make it a general-purpose query cache.
- **Context managers:** Learn `with Session(engine) as session:` and `with Session(engine) as session, session.begin():` so session cleanup and transaction boundaries are explicit.
- **Concurrency:** A `Session` or `AsyncSession` is mutable state and should not be shared by concurrent requests or tasks. Use one session per unit of work.

### **Models, defaults, and relationships**

- **Python versus database defaults:** `default=` is applied by SQLAlchemy when it generates an INSERT; `server_default=` is part of the database schema and can apply to inserts made outside the ORM too. Neither replaces a database constraint.
- **Callable Python defaults:** Pass a callable such as `default=datetime.now`, not a value computed once at import such as `default=datetime.now()`, when each inserted row needs a fresh timestamp.
- **Nullability and typing:** Make the Python annotation, `nullable` setting, foreign-key optionality, and relationship optionality agree (for example, `Mapped[int | None]` for a nullable integer foreign key).
- **Constraints versus ORM relationships:** A `ForeignKey` creates a database-level link; `relationship()` provides Python-level navigation. Defining one does not automatically define the other.
- **Relationship loading:** Learn lazy loading and the N+1 problem before using `joinedload()` or `selectinload()`. A relationship declaration does not mean related rows are always loaded.
- **Delete behavior:** Understand ORM cascades, database `ON DELETE`, and `delete-orphan` separately; select each deliberately for the intended lifecycle.
- **Many-to-many and composite keys:** Practice an association table, a composite primary key, and uniqueness/check constraints after one-to-many relationships.

### **Core, ORM, and result details**

- **ORM versus Core DML:** `session.add(object)` uses the ORM unit of work. `session.execute(insert(Model))` / `update(Model)` / `delete(Model)` execute set-based statements; review how they synchronize already-loaded ORM objects.
- **Result shapes:** Compare `Result`, `ScalarResult`, `Row`, and mapping results. Learn `mappings()` for dictionary-like rows and `unique()` when joined eager loads repeat parent rows.
- **Pagination correctness:** Always use a deterministic `order_by()` before `limit()`/`offset()`. For large or frequently changing tables, learn keyset pagination.
- **Safe SQL:** Use SQLAlchemy expressions and bound parameters for values. Do not construct SQL by concatenating user-provided strings.

### **Async and application boundaries**

- **Translate, do not mix:** `AsyncSession` has the same core concepts, but database operations such as `execute()`, `scalars()`, `flush()`, and `commit()` must be awaited. Use `create_async_engine()` with an async driver; do not pass an `asyncpg` URL to synchronous `create_engine()`.
- **Explicit async loading:** Avoid attribute access that triggers implicit lazy-load I/O. Use eager loading or SQLAlchemy's explicit async loading patterns.
- **FastAPI ownership:** Let the dependency manage session lifetime; decide clearly whether the endpoint, service, or transaction context owns commit/rollback.
- **Pydantic boundary:** Convert ORM objects to response schemas deliberately; do not expose session-bound ORM objects as an API contract.
- **Migrations:** Use Alembic to evolve an existing database. `Base.metadata.create_all()` is useful for isolated demos/tests, not a replacement for production migrations.
