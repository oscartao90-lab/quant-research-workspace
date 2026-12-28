"""Build a local DuckDB from the five catalogued source files."""
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
import duckdb

root = Path.home() / "Downloads" / "金融量化项目-原始资料"
final = Path(__file__).resolve().parent / "data" / "research.duckdb"
temporary = final.with_suffix(".duckdb.build")
sources = [("exit_gaps", "exit_gaps.csv"), ("no_trade_days", "no_trade_days.csv"), ("members", "members.parquet"), ("membership_intervals", "membership_intervals.parquet"), ("prices", "prices.parquet")]

def fingerprint(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

if final.exists() or temporary.exists():
    raise FileExistsError("Database or build file already exists; refusing to overwrite")
for _, name in sources:
    if not (root / name).is_file():
        raise FileNotFoundError(root / name)
final.parent.mkdir(parents=True, exist_ok=True)
db = duckdb.connect(str(temporary))
try:
    db.execute("CREATE TABLE provenance (table_name VARCHAR, source_path VARCHAR, sha256 VARCHAR, size_bytes BIGINT, row_count BIGINT, imported_utc VARCHAR)")
    for table, name in sources:
        path = root / name
        before = path.stat()
        digest = fingerprint(path)
        reader = "read_parquet(?)" if path.suffix == ".parquet" else "read_csv(?, header=true, all_varchar=true)"
        db.execute(f"CREATE TABLE {table} AS SELECT * FROM {reader}", [str(path)])
        source_count = db.execute(f"SELECT count(*) FROM {reader}", [str(path)]).fetchone()[0]
        stored_count = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        after = path.stat()
        if source_count != stored_count or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns or digest != fingerprint(path):
            raise RuntimeError(f"Validation failed: {name}")
        db.execute("INSERT INTO provenance VALUES (?, ?, ?, ?, ?, ?)", [table, str(path), digest, after.st_size, stored_count, datetime.now(timezone.utc).isoformat()])
        print(f"{table}: {stored_count} rows, sha256={digest}", flush=True)
finally:
    db.close()
os.link(temporary, final)
temporary.unlink()
print(f"Validated database: {final}")
