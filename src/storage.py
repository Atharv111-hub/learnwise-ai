"""Short, parameterized transactions. No user data in Streamlit caches."""

import os, sqlite3
from contextlib import contextmanager, closing
import streamlit as st
import psycopg

ERRORS = (OSError, sqlite3.Error, psycopg.Error)


def secret(name):
    if name in os.environ:
        return os.environ[name]
    try:
        return st.secrets.get(name)
    except FileNotFoundError:
        return None


def remote():
    return secret("LEARNWISE_DATABASE_URL")


@contextmanager
def transaction(path=None):
    url = remote()
    if url:
        with psycopg.connect(url, connect_timeout=6, prepare_threshold=None) as db:

            db.execute("SET LOCAL search_path TO learnwise_private")

            def run(sql, args=()):
                return db.execute(
                    sql.replace("?", "%s")
                    .replace(" BLOB", " BYTEA")
                    .replace(" REAL", " DOUBLE PRECISION"),
                    args,
                )

            yield run
    else:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db.execute


@contextmanager
def accounts(root):
    with transaction(root / "accounts.db") as run:
        run(
            "CREATE TABLE IF NOT EXISTS lw_accounts(name TEXT PRIMARY KEY, uid TEXT UNIQUE, salt BLOB, digest BLOB, failures INTEGER DEFAULT 0, until REAL DEFAULT 0)"
            if remote()
            else "CREATE TABLE IF NOT EXISTS accounts(name TEXT PRIMARY KEY, uid TEXT UNIQUE, salt BLOB, digest BLOB, failures INTEGER DEFAULT 0, until REAL DEFAULT 0)"
        )
        run(
            "CREATE TABLE IF NOT EXISTS lw_recovery(uid TEXT PRIMARY KEY, token TEXT NOT NULL)"
        )

        def execute(sql, args=()):
            return run(
                sql.replace("accounts", "lw_accounts") if remote() else sql, args
            )

        yield execute
