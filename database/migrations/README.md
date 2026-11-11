# Database Migrations

This directory holds database migration scripts managed by Alembic.

## Commands

Initialize Alembic (when ready for database modeling):
```bash
alembic init -t async migrations
```

Generate a migration:
```bash
alembic revision --autogenerate -m "create_initial_tables"
```

Apply migrations:
```bash
alembic upgrade head
```

