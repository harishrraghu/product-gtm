"""Append-only JSONL event log per project, with ids, entity references,
and caused_by links so any entity's provenance chain is traceable.

ponytail: files now; point read/write at SQLite when a real Phase 2
workload needs queries.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

RESERVED = {"id", "ts", "type", "entity_type", "entity_id", "source", "correlation_id", "caused_by"}


def log_event(pdir: Path, type_: str, entity_type: str = "", entity_id: str = "",
              source: str = "local", correlation_id: str = "", caused_by: str = "",
              **data) -> dict:
    assert not (RESERVED & set(data)), f"reserved event keys used: {RESERVED & set(data)}"
    event = {
        "id": "evt_" + uuid.uuid4().hex[:10],
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "type": type_,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "source": source,
        "correlation_id": correlation_id,
        "caused_by": caused_by,   # entity_id of the upstream cause
        "data": data,
    }
    pdir.mkdir(parents=True, exist_ok=True)
    with (pdir / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    return event


def read_events(pdir: Path) -> list[dict]:
    p = pdir / "events.jsonl"
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def trace(pdir: Path, entity_id: str) -> list[dict]:
    """Everything that happened to an entity, then recursively to whatever
    caused it: task -> decision -> feature request -> signal -> account."""
    events = read_events(pdir)
    chain, seen, frontier = [], set(), [entity_id]
    while frontier:
        eid_ = frontier.pop(0)
        if eid_ in seen:
            continue
        seen.add(eid_)
        for e in events:
            if e.get("entity_id") == eid_:
                chain.append(e)
                cause = e.get("caused_by")
                if cause and cause not in seen:
                    frontier.append(cause)
    order = {id(e): i for i, e in enumerate(events)}  # log position: stable within a second
    chain.sort(key=lambda e: order[id(e)])
    return chain
