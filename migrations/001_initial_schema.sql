-- Migration: Initial schema
-- Created: 2026-01-21
-- Description: Create the problems table with all required fields

CREATE TABLE IF NOT EXISTS problems (
    project TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    next_review DATE NOT NULL,
    interval INTEGER NOT NULL,
    completed_at TIMESTAMP NOT NULL,
    PRIMARY KEY (project, title)
);

-- Create an index on next_review for faster queries
CREATE INDEX IF NOT EXISTS idx_next_review ON problems(next_review);

-- Create an index on project for filtering
CREATE INDEX IF NOT EXISTS idx_project ON problems(project);
