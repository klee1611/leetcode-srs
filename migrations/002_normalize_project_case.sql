-- Migration: normalize_project_case
-- Created: 2026-01-29
-- Description: Normalize project names and enforce case-insensitive uniqueness

-- Step 1: Normalize existing project names (update "Neetcode" to "NeetCode")
UPDATE problems 
SET project = 'NeetCode' 
WHERE LOWER(project) = 'neetcode';

-- Step 2: Create a new table with case-insensitive unique constraint
CREATE TABLE problems_new (
    project TEXT NOT NULL COLLATE NOCASE,
    title TEXT NOT NULL COLLATE NOCASE,
    url TEXT NOT NULL,
    next_review DATE NOT NULL,
    interval INTEGER NOT NULL,
    completed_at TIMESTAMP NOT NULL,
    PRIMARY KEY (project, title)
);

-- Step 3: Copy data to new table
INSERT INTO problems_new 
SELECT project, title, url, next_review, interval, completed_at 
FROM problems;

-- Step 4: Drop old table and rename new one
DROP TABLE problems;
ALTER TABLE problems_new RENAME TO problems;

-- Step 5: Recreate indexes
CREATE INDEX IF NOT EXISTS idx_next_review ON problems(next_review);
CREATE INDEX IF NOT EXISTS idx_project ON problems(project);
