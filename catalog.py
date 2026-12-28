"""Local, read-only source catalog and CSV import; no remote access."""
import csv
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / "Downloads" / "金融量化项目-原始资料"
DB = Path(__file__).resolve().parent / "data" / "research.sqlite3"
NAMES = ("exit_gaps.csv", "no_trade_days.csv", "members.parquet", "membership_intervals.parquet", "prices.parquet")

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL, modified_ns INTEGER NOT NULL, format TEXT NOT NULL, headers_json TEXT, row_count INTEGER, status TEXT NOT NULL, imported_utc TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS csv_rows (path TEXT NOT NULL REFERENCES files(path), row_number INTEGER NOT NULL, values_json TEXT NOT NULL, PRIMARY KEY(path, row_number))")
        for name in NAMES:
            path = ROOT / name
            if not path.is_file():
                print(f"MISSING: {path}")
                continue
            before = path.stat()
            digest = sha256(path)
            headers, rows = None, None
            if path.suffix.lower() == ".csv":
                with path.open("r", encoding="utf-8-sig", newline="") as source:
                    reader = csv.reader(source)
                    headers = next(reader, [])
                    rows = list(reader)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise RuntimeError(f"Source changed during import: {path}")
            status = "csv_imported" if rows is not None else "metadata_only_parquet"
            db.execute("INSERT INTO files VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(path) DO UPDATE SET sha256=excluded.sha256, size_bytes=excluded.size_bytes, modified_ns=excluded.modified_ns, format=excluded.format, headers_json=excluded.headers_json, row_count=excluded.row_count, status=excluded.status, imported_utc=excluded.imported_utc", (str(path), digest, after.st_size, after.st_mtime_ns, path.suffix.lower(), json.dumps(headers, ensure_ascii=False) if headers is not None else None, len(rows) if rows is not None else None, status, datetime.now(timezone.utc).isoformat()))
            db.execute("DELETE FROM csv_rows WHERE path=?", (str(path),))
            if rows is not None:
                db.executemany("INSERT INTO csv_rows VALUES (?,?,?)", ((str(path), i, json.dumps(row, ensure_ascii=False)) for i, row in enumerate(rows, 1)))
            print(f"{name}: {status}, rows={len(rows) if rows is not None else 'not imported'}, sha256={digest}")
    print(f"Database: {DB}")

if __name__ == "__main__":
    main()
