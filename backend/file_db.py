"""
File-based async database for desktop mode (no MongoDB needed).
Mimics the motor.motor_asyncio interface for beats collection.
"""
import json
import os
import asyncio
from pathlib import Path
from datetime import datetime, timezone

DATA_DIR = Path(os.environ.get("TRAP_DATA_DIR", str(Path.home() / ".trapstudiopro")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_FILE = DATA_DIR / "beats.json"


class _Cursor:
    def __init__(self, docs, projection=None, sort_key=None, sort_dir=1):
        self._docs = docs
        self._projection = projection
        self._sort_key = sort_key
        self._sort_dir = sort_dir

    def sort(self, key, direction=-1):
        self._sort_key = key
        self._sort_dir = direction
        return self

    async def to_list(self, length=100):
        docs = list(self._docs)
        if self._sort_key:
            docs.sort(key=lambda d: d.get(self._sort_key, ""), reverse=(self._sort_dir == -1))
        docs = docs[:length]
        if self._projection:
            docs = [self._apply_proj(d) for d in docs]
        return docs

    def _apply_proj(self, doc):
        if not self._projection:
            return doc
        out = dict(doc)
        for k, v in self._projection.items():
            if v == 0 and k in out:
                del out[k]
        return out


class _Collection:
    def __init__(self, name):
        self.name = name
        self._lock = asyncio.Lock()

    def _load(self):
        if DB_FILE.exists():
            try:
                with open(DB_FILE, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def _save(self, docs):
        with open(DB_FILE, "w") as f:
            json.dump(docs, f, indent=2, default=str)

    async def insert_one(self, doc):
        async with self._lock:
            docs = self._load()
            docs.append(dict(doc))
            self._save(docs)

    async def find_one(self, query, projection=None):
        docs = self._load()
        for d in docs:
            if all(d.get(k) == v for k, v in query.items()):
                if projection:
                    d = {k: v for k, v in d.items() if k not in [pk for pk, pv in projection.items() if pv == 0]}
                return d
        return None

    def find(self, query=None, projection=None):
        docs = self._load()
        if query:
            docs = [d for d in docs if all(d.get(k) == v for k, v in query.items())]
        return _Cursor(docs, projection)

    async def delete_one(self, query):
        async with self._lock:
            docs = self._load()
            new_docs = []
            deleted = False
            for d in docs:
                if not deleted and all(d.get(k) == v for k, v in query.items()):
                    deleted = True
                    continue
                new_docs.append(d)
            self._save(new_docs)


class FileDB:
    """Drop-in replacement for motor db object."""
    def __init__(self):
        self.beats = _Collection("beats")


def get_file_db():
    return FileDB()
