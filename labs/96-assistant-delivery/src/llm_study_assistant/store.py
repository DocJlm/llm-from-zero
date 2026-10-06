"""One business database and a separate lifetime writer lock.

All business writes happen through this parent-owned connection. Network
workers must never be passed this object or the workspace path.
"""

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from .jsonio import AppError, canonical, loads, require, sha


TABLES = {
    "metadata": "",
    "configurations": "",
    "policy": "",
    "document_revisions": "",
    "tasks": "",
    "attempts": ", task_id TEXT NOT NULL REFERENCES tasks(id), config_id TEXT NOT NULL REFERENCES configurations(id)",
    "requests": ", attempt_id TEXT NOT NULL UNIQUE REFERENCES attempts(id)",
    "retrievals": ", attempt_id TEXT NOT NULL UNIQUE REFERENCES attempts(id)",
    "packets": ", attempt_id TEXT NOT NULL REFERENCES attempts(id)",
    "raw_artifacts": ", attempt_id TEXT NOT NULL REFERENCES attempts(id), body BLOB NOT NULL",
    "checks": ", attempt_id TEXT NOT NULL REFERENCES attempts(id)",
    "drafts": ", attempt_id TEXT NOT NULL REFERENCES attempts(id), packet_id TEXT NOT NULL REFERENCES packets(id), check_id TEXT NOT NULL REFERENCES checks(id)",
    "note_revisions": ", draft_id TEXT NOT NULL REFERENCES drafts(id)",
    "operations": "",
    "reviews": ", draft_id TEXT NOT NULL REFERENCES drafts(id)",
}
POINTERS = {"current_documents": "document_revisions", "notes": "note_revisions",
            "current_configuration": "configurations"}
EXTRAS = {"attempts": ("task_id", "config_id"), "requests": ("attempt_id",),
          "retrievals": ("attempt_id",), "packets": ("attempt_id",),
          "raw_artifacts": ("attempt_id", "body"), "checks": ("attempt_id",),
          "drafts": ("attempt_id", "packet_id", "check_id"),
          "note_revisions": ("draft_id",), "reviews": ("draft_id",)}


def connect(path, *, readonly=False):
    if readonly:
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True,
                                     autocommit=True, check_same_thread=False)
    else:
        connection = sqlite3.connect(path, autocommit=True, check_same_thread=False)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=2000")
        connection.execute("PRAGMA foreign_keys=ON")
        if not readonly:
            require(connection.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete",
                    "sqlite_configuration")
            connection.execute("PRAGMA synchronous=EXTRA")
            require(connection.execute("PRAGMA synchronous").fetchone()[0] == 3, "sqlite_configuration")
        require(connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1, "sqlite_configuration")
        return connection
    except BaseException:
        # Initialization can fail before the caller owns this handle (for
        # example journal-mode readback against a locked database on Windows).
        connection.close()
        raise


class Store:
    def __init__(self, workspace, *, writable=False, initialize=False):
        self.directory = Path(workspace).resolve()
        self.path = self.directory / "app.sqlite3"
        self.writable = writable
        self.mutex = threading.RLock()
        self.lock = self.connection = None
        if initialize:
            self.directory.mkdir(parents=True, exist_ok=True)
        require(self.directory.is_dir(), "workspace_missing")
        try:
            if writable:
                try:
                    self.lock = connect(self.directory / "writer-lock.sqlite3")
                    self.lock.execute("BEGIN EXCLUSIVE")
                except sqlite3.Error as exc:
                    code = getattr(exc, "sqlite_errorcode", 0) & 0xff
                    raise AppError("workspace_busy" if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
                                   else "workspace_lock_error") from exc
            require(not initialize or not self.path.exists(), "workspace_exists")
            require(initialize or self.path.is_file(), "workspace_missing")
            self.connection = connect(self.path, readonly=not writable)
            if initialize:
                with self.transaction() as con:
                    for name, extra in TABLES.items():
                        con.execute(f"CREATE TABLE {name} (id TEXT PRIMARY KEY, payload BLOB NOT NULL, sha256 TEXT NOT NULL{extra})")
                    for name, target in POINTERS.items():
                        con.execute(f"CREATE TABLE {name} (id TEXT PRIMARY KEY, target TEXT NOT NULL REFERENCES {target}(id))")
                    con.execute("CREATE TABLE events (attempt_id TEXT NOT NULL REFERENCES attempts(id), seq INTEGER NOT NULL, payload BLOB NOT NULL, sha256 TEXT NOT NULL, PRIMARY KEY(attempt_id,seq))")
                    self.put(con, "metadata", "schema", {"version": "lab96.db.v1"})
            require(self.get(self.connection, "metadata", "schema") == {"version": "lab96.db.v1"},
                    "unsupported_workspace_version")
        except BaseException:
            self.close()
            raise

    def close(self):
        for name in ("connection", "lock"):
            value = getattr(self, name, None)
            if value is not None:
                value.close()
                setattr(self, name, None)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    @contextmanager
    def transaction(self):
        require(self.writable, "read_only")
        with self.mutex:
            con = self.connection
            require(con is not None and not con.in_transaction, "transaction_state")
            try:
                con.execute("BEGIN IMMEDIATE")
            except sqlite3.Error as exc:
                raise AppError("database_busy", outcome="not_committed") from exc
            try:
                yield con
            except BaseException as original_error:
                rolled_back = False
                try:
                    if con.in_transaction:
                        con.execute("ROLLBACK")
                        rolled_back = True
                except sqlite3.Error as exc:
                    raise AppError("transaction_unknown", outcome="unknown") from exc
                if isinstance(original_error, AppError) and original_error.outcome is None and rolled_back:
                    original_error.outcome = "not_committed"
                elif isinstance(original_error, sqlite3.Error):
                    raise AppError("transaction_not_committed" if rolled_back else "transaction_unknown",
                                   outcome="not_committed" if rolled_back else "unknown") from original_error
                raise
            try:
                con.execute("COMMIT")
            except sqlite3.Error as exc:
                try:
                    if con.in_transaction:
                        con.execute("ROLLBACK")
                    else:
                        raise AppError("transaction_unknown", outcome="unknown") from exc
                except sqlite3.Error as rollback_error:
                    raise AppError("transaction_unknown", outcome="unknown") from rollback_error
                raise AppError("transaction_not_committed", outcome="not_committed") from exc

    @contextmanager
    def snapshot(self):
        con = connect(self.path, readonly=True)
        try:
            con.execute("BEGIN")
            yield con
        finally:
            if con.in_transaction:
                con.execute("ROLLBACK")
            con.close()

    @staticmethod
    def _decode(row):
        if row is None:
            return None
        raw = bytes(row["payload"])
        require(sha(raw) == row["sha256"], "record_digest")
        # Internal objects include bounded collections of user objects. This is
        # not an external request byte/depth limit.
        return loads(raw, cap=8 * 1048576, max_depth=32)

    def get(self, con, table, key, *, required=True):
        require(table in TABLES, "internal_table")
        row = con.execute(f"SELECT payload,sha256 FROM {table} WHERE id=?", (key,)).fetchone()
        require(row is not None or not required, "record_missing")
        return self._decode(row)

    def all(self, con, table):
        require(table in TABLES, "internal_table")
        return [self._decode(row) for row in con.execute(f"SELECT payload,sha256 FROM {table} ORDER BY id")]

    def put(self, con, table, key, value, **extra):
        require(table in TABLES and set(extra) == set(EXTRAS.get(table, ())), "internal_table")
        raw = canonical(value)
        columns = ["id", "payload", "sha256", *EXTRAS.get(table, ())]
        values = [key, raw, sha(raw), *(extra[k] for k in EXTRAS.get(table, ()))]
        update = ",".join(f"{col}=excluded.{col}" for col in columns[1:])
        con.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)}) ON CONFLICT(id) DO UPDATE SET {update}", values)

    def point(self, con, table, key, target):
        require(table in POINTERS, "internal_table")
        con.execute(f"INSERT INTO {table}(id,target) VALUES (?,?) ON CONFLICT(id) DO UPDATE SET target=excluded.target", (key, target))

    def pointed(self, con, table, key, *, required=True):
        require(table in POINTERS, "internal_table")
        row = con.execute(f"SELECT target FROM {table} WHERE id=?", (key,)).fetchone()
        require(row is not None or not required, "record_missing")
        return None if row is None else self.get(con, POINTERS[table], row[0])

    def current_documents(self, con):
        return [self.get(con, "document_revisions", row[0]) for row in
                con.execute("SELECT target FROM current_documents ORDER BY id")]

    def event(self, con, value):
        raw = canonical(value)
        con.execute("INSERT INTO events VALUES (?,?,?,?)",
                    (value["attempt_id"], value["seq"], raw, sha(raw)))

    def events(self, con, attempt_id):
        return [self._decode(row) for row in con.execute(
            "SELECT payload,sha256 FROM events WHERE attempt_id=? ORDER BY seq", (attempt_id,))]

    def raw_body(self, con, artifact_id):
        row = con.execute("SELECT body FROM raw_artifacts WHERE id=?", (artifact_id,)).fetchone()
        require(row is not None, "record_missing")
        return bytes(row[0])
