"""Small Python/SQLite contract probe, not Lab94 or a crash-recovery result."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,sqlite3,sys,time

root=Path(__file__).resolve().parents[1]
base=root/".references/application-task-state-storage-probe"
output=root/"research/application-task-state-storage-probe.json"
assert not base.exists() and not output.exists()
base.mkdir()
path=base/"probe.sqlite3"
started=time.perf_counter()
connections=[]
observations=[]
def connect():
    c=sqlite3.connect(path,autocommit=True,timeout=0.05)
    connections.append(c)
    assert c.execute("PRAGMA journal_mode=DELETE").fetchone()[0]=="delete"
    c.execute("PRAGMA synchronous=EXTRA")
    c.execute("PRAGMA foreign_keys=ON")
    assert c.execute("PRAGMA synchronous").fetchone()[0]==3
    assert c.execute("PRAGMA foreign_keys").fetchone()[0]==1
    return c
def state(c):
    return {"python_autocommit":c.autocommit,"in_transaction":c.in_transaction}
def busy(action):
    start=time.perf_counter()
    try:
        action()
    except sqlite3.OperationalError as error:
        assert error.sqlite_errorcode==sqlite3.SQLITE_BUSY
        return {"name":error.sqlite_errorname,"code":error.sqlite_errorcode,
                "elapsed_seconds":time.perf_counter()-start}
    raise AssertionError("Expected SQLITE_BUSY was absent")
try:
    a=connect();b=connect()
    config={"journal_mode":a.execute("PRAGMA journal_mode").fetchone()[0],
            "synchronous":a.execute("PRAGMA synchronous").fetchone()[0],
            "foreign_keys":a.execute("PRAGMA foreign_keys").fetchone()[0],
            "busy_timeout_ms":a.execute("PRAGMA busy_timeout").fetchone()[0]}
    a.execute("CREATE TABLE values_seen(id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
    a.execute("BEGIN IMMEDIATE")
    a.execute("INSERT INTO values_seen VALUES (?,?)",(1,"committed"))
    before=state(a);a.commit();after=state(a)
    assert before==after=={"python_autocommit":True,"in_transaction":True}
    assert b.execute("SELECT count(*) FROM values_seen").fetchone()[0]==0
    a.execute("COMMIT")
    assert not a.in_transaction
    assert b.execute("SELECT count(*) FROM values_seen").fetchone()[0]==1
    observations.append({"case":"explicit_commit_vs_python_method","before":before,"after_method":after,
                         "other_connection_before_sql_commit":0,"other_connection_after_sql_commit":1})
    a.execute("BEGIN IMMEDIATE")
    a.execute("INSERT INTO values_seen VALUES (?,?)",(2,"rolled back"))
    a.rollback()
    assert a.in_transaction
    a.execute("ROLLBACK")
    assert b.execute("SELECT count(*) FROM values_seen").fetchone()[0]==1
    observations.append({"case":"explicit_rollback_vs_python_method","method_left_transaction_active":True,
                         "count_after_sql_rollback":1})
    with a:
        a.execute("BEGIN IMMEDIATE")
        a.execute("INSERT INTO values_seen VALUES (?,?)",(3,"context manager does not commit"))
    assert a.in_transaction
    a.execute("ROLLBACK")
    observations.append({"case":"connection_context_manager_autocommit_true","transaction_remained_open":True,
                         "cleanup":"explicit SQL ROLLBACK"})
    a.execute("BEGIN IMMEDIATE")
    error=busy(lambda:b.execute("BEGIN IMMEDIATE"))
    assert a.in_transaction and not b.in_transaction
    a.execute("ROLLBACK")
    observations.append({"case":"second_writer_busy","error":error})
    b.execute("BEGIN")
    assert b.execute("SELECT count(*) FROM values_seen").fetchone()[0]==1
    a.execute("BEGIN IMMEDIATE")
    a.execute("INSERT INTO values_seen VALUES (?,?)",(4,"reader prevents commit"))
    error=busy(lambda:a.execute("COMMIT"))
    assert a.in_transaction
    a.execute("ROLLBACK");b.execute("ROLLBACK")
    observations.append({"case":"commit_busy_preserves_active_transaction","error":error,
                         "cleanup":"explicit SQL ROLLBACK, no operation replay"})
finally:
    for c in connections:
        if c.in_transaction:c.execute("ROLLBACK")
        c.close()
with sqlite3.connect(path,autocommit=True) as check:
    rows=check.execute("SELECT id,value FROM values_seen ORDER BY id").fetchall()
    assert rows==[(1,"committed")]
check.close()
record={"date":datetime.now(timezone.utc).isoformat(),"status":"five_scoped_contract_probes_passed",
        "python":sys.version,"sqlite_runtime":sqlite3.sqlite_version,"config":config,
        "observations":observations,"reopened_rows":rows,
        "wall_seconds":time.perf_counter()-started,
        "database":{"path":path.relative_to(root).as_posix(),"bytes":path.stat().st_size,
                    "sha256":hashlib.sha256(path.read_bytes()).hexdigest()},
        "scope":"Two local connections plus reopen. No process interruption, power-loss test, Lab94 controller or model/API execution.",
        "source":{"path":Path(__file__).relative_to(root).as_posix(),"sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}
with output.open("xb") as f:f.write((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"status":record["status"],"observations":observations,"wall_seconds":record["wall_seconds"]},ensure_ascii=False))
