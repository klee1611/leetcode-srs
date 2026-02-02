# Database Migrations Guide

## Overview

This project uses a simple, file-based migration system to manage database schema changes. Migrations are SQL files that are applied in order and tracked in the database.

## Quick Start

```bash
# Apply all pending migrations
uv run migrate.py

# Check what migrations have been applied
uv run migrate.py status

# Create a new migration
uv run migrate.py create add_new_column
```

## Migration Files

Migrations are stored in `migrations/` directory with the naming convention:
```
NNN_description.sql
```

Where:
- `NNN` is a sequential number (001, 002, 003, etc.)
- `description` is a snake_case description of what the migration does

## Migration Tracking

The system tracks applied migrations in a `migrations` table:

```sql
CREATE TABLE migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT UNIQUE NOT NULL,
    applied_at TIMESTAMP NOT NULL
)
```

## Creating a New Migration

1. Run the create command:
   ```bash
   uv run migrate.py create your_migration_name
   ```

2. Edit the generated file in `migrations/`:
   ```sql
   -- Migration: your_migration_name
   -- Created: 2026-01-21
   -- Description: Add your description here

   -- Write your SQL here
   ALTER TABLE problems ADD COLUMN new_field TEXT;
   ```

3. Apply the migration:
   ```bash
   uv run migrate.py
   ```

## Best Practices

### DO:
- ✅ Keep migrations small and focused
- ✅ Test migrations on a copy of production data first
- ✅ Use descriptive names
- ✅ Add comments explaining complex changes
- ✅ Make migrations idempotent when possible (use `IF NOT EXISTS`, etc.)

### DON'T:
- ❌ Modify existing migration files after they've been applied
- ❌ Delete migration files
- ❌ Skip migration numbers
- ❌ Mix schema changes with data migrations in the same file

## Example Migrations

### Adding a Column
```sql
-- Migration: add_difficulty_score
-- Created: 2026-01-21
-- Description: Add numerical difficulty score

ALTER TABLE problems ADD COLUMN difficulty_score INTEGER DEFAULT 0;
```

### Adding an Index
```sql
-- Migration: index_completed_at
-- Created: 2026-01-21
-- Description: Add index for faster date queries

CREATE INDEX IF NOT EXISTS idx_completed_at ON problems(completed_at);
```

### Creating a New Table
```sql
-- Migration: create_tags_table
-- Created: 2026-01-21
-- Description: Create tags table for problem categorization

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS problem_tags (
    problem_project TEXT NOT NULL,
    problem_title TEXT NOT NULL,
    tag_id INTEGER NOT NULL,
    FOREIGN KEY (tag_id) REFERENCES tags(id),
    FOREIGN KEY (problem_project, problem_title) REFERENCES problems(project, title),
    PRIMARY KEY (problem_project, problem_title, tag_id)
);
```

## Rollback Strategy

This simple migration system doesn't have automatic rollback. To rollback:

1. Create a new migration that reverses the changes
2. Or restore from a database backup

For production use, consider using more advanced tools like:
- [Alembic](https://alembic.sqlalchemy.org/) (Python)
- [migrate](https://github.com/golang-migrate/migrate) (Go)
- [Flyway](https://flywaydb.org/) (Java/multi-language)

## Troubleshooting

### Migration fails halfway
If a migration fails, it won't be marked as applied. Fix the SQL and run `migrate.py` again.

### Need to skip a migration
Manually insert a record into the migrations table:
```sql
INSERT INTO migrations (filename, applied_at) 
VALUES ('NNN_migration_name.sql', datetime('now'));
```

### Reset everything
```bash
rm leetcode_srs.db
uv run migrate.py
```
