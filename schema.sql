CREATE TABLE IF NOT EXISTS journal (
  id INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT (datetime('now')),
  title TEXT NOT NULL, body TEXT);

CREATE TABLE IF NOT EXISTS meetings (
  id INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT (datetime('now')),
  title TEXT NOT NULL, held_on TEXT, notes TEXT);

CREATE TABLE IF NOT EXISTS contacts (
  id INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT (datetime('now')),
  name TEXT NOT NULL, company TEXT, role TEXT, email TEXT, notes TEXT);

CREATE TABLE IF NOT EXISTS projects (
  id INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT (datetime('now')),
  name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active', due TEXT, notes TEXT);

CREATE TABLE IF NOT EXISTS knowledge (
  id INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT (datetime('now')),
  title TEXT NOT NULL, body TEXT, source TEXT);

CREATE TABLE IF NOT EXISTS files (
  id INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT (datetime('now')),
  name TEXT NOT NULL, category TEXT NOT NULL, summary TEXT, path TEXT NOT NULL UNIQUE);
