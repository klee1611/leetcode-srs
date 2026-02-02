#!/usr/bin/env python3
"""
Database migration manager for LeetCode SRS.
Tracks and applies SQL migrations in order.
"""

import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime

DB_FILE = os.environ.get("DB_FILE", "leetcode_srs.db")
MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def get_db():
    """Get database connection."""
    return sqlite3.connect(DB_FILE)


def init_migrations_table():
    """Create migrations tracking table if it doesn't exist."""
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS migrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT UNIQUE NOT NULL,
                    applied_at TIMESTAMP NOT NULL
                )''')
    conn.commit()
    conn.close()


def get_applied_migrations():
    """Get list of already applied migrations."""
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT filename FROM migrations ORDER BY id")
    applied = [row[0] for row in c.fetchall()]
    conn.close()
    return applied


def get_pending_migrations():
    """Get list of migrations that haven't been applied yet."""
    if not MIGRATIONS_DIR.exists():
        return []
    
    all_migrations = sorted([f.name for f in MIGRATIONS_DIR.glob("*.sql")])
    applied = get_applied_migrations()
    return [m for m in all_migrations if m not in applied]


def apply_migration(filename):
    """Apply a single migration file."""
    filepath = MIGRATIONS_DIR / filename
    
    print(f"Applying migration: {filename}")
    
    with open(filepath, 'r') as f:
        sql = f.read()
    
    conn = get_db()
    c = conn.cursor()
    
    try:
        # Execute the migration SQL
        c.executescript(sql)
        
        # Record that this migration was applied
        c.execute("INSERT INTO migrations (filename, applied_at) VALUES (?, ?)",
                  (filename, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        
        conn.commit()
        print(f"✅ Successfully applied: {filename}")
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Failed to apply {filename}: {e}")
        return False
    finally:
        conn.close()


def migrate():
    """Run all pending migrations."""
    init_migrations_table()
    
    pending = get_pending_migrations()
    
    if not pending:
        print("✅ Database is up to date. No migrations to apply.")
        return True
    
    print(f"Found {len(pending)} pending migration(s):\n")
    for m in pending:
        print(f"  - {m}")
    print()
    
    success = True
    for migration in pending:
        if not apply_migration(migration):
            success = False
            break
    
    if success:
        print("\n✅ All migrations applied successfully!")
    else:
        print("\n❌ Migration failed. Please fix the issue and try again.")
        sys.exit(1)
    
    return success


def status():
    """Show migration status."""
    init_migrations_table()
    
    applied = get_applied_migrations()
    pending = get_pending_migrations()
    
    print("📊 Migration Status:\n")
    
    if applied:
        print(f"✅ Applied migrations ({len(applied)}):")
        for m in applied:
            print(f"   - {m}")
    else:
        print("   No migrations applied yet.")
    
    print()
    
    if pending:
        print(f"⏳ Pending migrations ({len(pending)}):")
        for m in pending:
            print(f"   - {m}")
    else:
        print("   No pending migrations.")


def create_migration(name):
    """Create a new migration file template."""
    if not MIGRATIONS_DIR.exists():
        MIGRATIONS_DIR.mkdir(parents=True)
    
    # Get next migration number
    existing = sorted([f.name for f in MIGRATIONS_DIR.glob("*.sql")])
    if existing:
        last_num = int(existing[-1].split('_')[0])
        next_num = last_num + 1
    else:
        next_num = 1
    
    filename = f"{next_num:03d}_{name}.sql"
    filepath = MIGRATIONS_DIR / filename
    
    template = f"""-- Migration: {name}
-- Created: {datetime.now().strftime('%Y-%m-%d')}
-- Description: TODO

-- Write your SQL migration here
"""
    
    with open(filepath, 'w') as f:
        f.write(template)
    
    print(f"✅ Created migration: {filepath}")
    print(f"   Edit this file and run 'python migrate.py' to apply it.")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "status":
            status()
        elif command == "create" and len(sys.argv) > 2:
            migration_name = "_".join(sys.argv[2:])
            create_migration(migration_name)
        else:
            print("Usage:")
            print("  python migrate.py           # Apply pending migrations")
            print("  python migrate.py status    # Show migration status")
            print("  python migrate.py create <name>  # Create new migration")
    else:
        migrate()
