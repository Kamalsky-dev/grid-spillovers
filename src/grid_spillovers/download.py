"""Download the files in data/sources.csv and record their SHA-256 in data/manifest.csv.

An existing file is kept if it matches the manifest. Run: python -m grid_spillovers.download
"""
import csv
import datetime as dt
import hashlib
import tarfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.csv"


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(row, known):
    target = RAW / row["file"]
    if not (target.exists() and known.get(row["file"], {}).get("sha256") == sha256(target)):
        part = target.with_name(target.name + ".part")
        request = urllib.request.Request(row["url"], headers={"User-Agent": "python-urllib"})
        with urllib.request.urlopen(request, timeout=120) as r, open(part, "wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
        part.replace(target)
        known = {}
    digest = sha256(target)
    old = known.get(row["file"], {})
    return {"file": row["file"], "bytes": target.stat().st_size, "sha256": digest,
            "downloaded": old.get("downloaded") or dt.date.today().isoformat()}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    sources = list(csv.DictReader(open(ROOT / "data" / "sources.csv", encoding="utf-8")))
    known = {r["file"]: r for r in csv.DictReader(open(MANIFEST))} if MANIFEST.exists() else {}
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(lambda r: fetch(r, known), sources))
    for row, source in zip(rows, sources):
        if "sha256 " in source["notes"]:
            assert row["sha256"] == source["notes"].split("sha256 ")[1][:64], f"{row['file']} differs from its published hash"
        if row["file"] in known and known[row["file"]]["sha256"] != row["sha256"]:
            print("WARNING: changed since the manifest was written:", row["file"])
    if any(r["file"] not in known for r in rows):  # add new files, keep the old lines as they are
        rows = [known.get(r["file"], r) for r in rows]
        with open(MANIFEST, "w", newline="") as f:
            w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    unpacked = RAW / "backcast"
    if not unpacked.exists():
        with tarfile.open(RAW / "dashboard-cache.tar.gz") as t:
            t.extractall(unpacked, filter="data")
    for row in rows:
        print(f"{row['file']:36}{int(row['bytes']) / 1e6:8.1f} MB  {row['sha256'][:12]}")


if __name__ == "__main__":
    main()
