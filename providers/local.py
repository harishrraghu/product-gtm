"""Phase 1 implementations: file-backed, offline, $0. These are the reference
implementations of every contract in base.py."""

import json
from datetime import date
from pathlib import Path

from models import (Account, Activity, Contact, Meeting, Message, Opportunity,
                    Signal, to_dict)


class PipelineProspectProvider:
    """Accounts + signals from the prospects stage's JSON — the pipeline IS the provider."""

    def __init__(self, pdir: Path):
        self.pdir = pdir

    def _rows(self) -> list[dict]:
        p = self.pdir / "prospects.json"
        if not p.exists():
            return []
        rows = json.loads(p.read_text(encoding="utf-8"))
        return rows if isinstance(rows, list) else rows.get("prospects", [])

    def search_accounts(self, criteria: dict) -> list[Account]:
        return [Account(
            name=r.get("company", r.get("name", "?")),
            icp_score=int(r.get("fit", r.get("icp_score", 0))),
            signals=[Signal(account=r.get("company", "?"), type="mention", description=s,
                            source=";".join(r.get("sources", [])))
                     for s in r.get("signals", [])],
        ) for r in self._rows()]

    def get_account(self, account_id: str) -> Account | None:
        return next((a for a in self.search_accounts({}) if a.id == account_id), None)

    def search_contacts(self, account: Account, persona: str) -> list[Contact]:
        row = next((r for r in self._rows() if r.get("company") == account.name), {})
        title = row.get("buyer_title") or persona
        return [Contact(account=account.name, title=title, source="prospects stage")]

    def get_contact(self, account: Account, title: str) -> Contact | None:
        return next((c for c in self.search_contacts(account, title) if c.title == title), None)


class LocalEnrichmentProvider:
    """No-op enrichment: Phase 1 enrichment happens in the brief/prospects stages."""

    def enrich_account(self, account: Account) -> Account:
        return account

    def enrich_contact(self, contact: Contact) -> Contact:
        return contact


class PipelineSignalProvider:
    """Signals already gathered by the prospects stage ride on the Account."""

    def get_signals(self, account: Account) -> list[Signal]:
        return account.signals


class FileCRMProvider:
    """crm.json — a CRM before 5 customers is procrastination."""

    def __init__(self, pdir: Path):
        self.path = pdir / "crm.json"

    def _load(self) -> dict:
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            data = {}
        for key in ("accounts", "deals"):
            data.setdefault(key, {})
        for key in ("contacts", "activities", "notes", "tasks"):
            data.setdefault(key, [])
        return data

    def _save(self, data: dict) -> None:
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def upsert_account(self, account: Account) -> None:
        data = self._load()
        data["accounts"][account.name] = to_dict(account)
        self._save(data)

    def upsert_contact(self, contact: Contact) -> None:
        data = self._load()
        data["contacts"] = [c for c in data["contacts"]
                            if not (c["account"] == contact.account and c["title"] == contact.title)]
        data["contacts"].append(to_dict(contact))
        self._save(data)

    def get_account(self, name: str) -> dict | None:
        return self._load()["accounts"].get(name)

    def create_deal(self, opportunity: Opportunity) -> None:
        data = self._load()
        data["deals"][opportunity.id] = to_dict(opportunity)
        self._save(data)

    update_deal = create_deal  # same upsert semantics for a file store

    def get_deal(self, opportunity_id: str) -> dict | None:
        return self._load()["deals"].get(opportunity_id)

    def create_activity(self, activity: Activity) -> None:
        data = self._load()
        data["activities"].append(to_dict(activity))
        self._save(data)

    def create_note(self, account: str, note: str) -> None:
        data = self._load()
        data["notes"].append({"account": account, "note": note, "date": date.today().isoformat()})
        self._save(data)

    def create_task(self, account: str, task: str) -> None:
        data = self._load()
        data["tasks"].append({"account": account, "task": task, "done": False})
        self._save(data)


class DraftOnlyOutreachProvider:
    """Phase 1 rule enforced in code: nothing sends, ever."""

    def __init__(self, pdir: Path):
        self.path = pdir / "drafts.json"

    def _load(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def create_draft(self, message: Message) -> Message:
        drafts = self._load()
        drafts.append(to_dict(message))
        self.path.write_text(json.dumps(drafts, indent=2), encoding="utf-8")
        return message

    def send(self, message: Message) -> None:
        raise PermissionError("draft-only outreach: a human reviews and sends every message; "
                              "switch the 'outreach' provider to 'smtp' to send approved drafts")

    def get_message(self, account: str) -> list[Message]:
        return [Message(**d) for d in self._load() if d["account"] == account]

    def get_replies(self, account: str) -> list[str]:
        return []  # replies arrive in the founder's own inbox in Phase 1

    def stop_sequence(self, account: str) -> None:
        pass  # nothing sends, so nothing to stop


class TranscriptFileMeetingProvider:
    """Meeting.transcript is a file path (from Meetily/faster-whisper/manual notes)."""

    def get_transcript(self, meeting: Meeting) -> str:
        p = Path(meeting.transcript)
        return p.read_text(encoding="utf-8") if p.exists() else meeting.transcript


class GraphifyCodeIntelligence:
    """Uses the graph the user built with /graphify: report for describe(),
    graph.json node/edge queries for query()."""

    def describe(self, repo: Path) -> str:
        report = repo / "graphify-out" / "GRAPH_REPORT.md"
        return report.read_text(encoding="utf-8") if report.exists() else ""

    def query(self, repo: Path, question: str) -> str:
        graph_path = repo / "graphify-out" / "graph.json"
        if not graph_path.exists():
            return ""
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        nodes = graph.get("nodes", [])
        edges = graph.get("edges", graph.get("links", []))
        words = {w for w in question.lower().split() if len(w) > 3}

        def text_of(n: dict) -> str:
            return " ".join(str(v) for v in n.values() if isinstance(v, str)).lower()

        hits = [n for n in nodes if any(w in text_of(n) for w in words)][:10]
        if not hits:
            return ""
        hit_ids = {n.get("id") for n in hits}
        neighbors = {e.get("target") if e.get("source") in hit_ids else e.get("source")
                     for e in edges
                     if e.get("source") in hit_ids or e.get("target") in hit_ids} - hit_ids
        by_id = {n.get("id"): n for n in nodes}
        lines = ["Code-graph nodes matching the question:"]
        lines += [f"- {n.get('label', n.get('id'))} ({n.get('type', '?')}): {n.get('file', n.get('path', ''))}"
                  for n in hits]
        near = [by_id[i] for i in list(neighbors)[:15] if i in by_id]
        if near:
            lines.append("Connected nodes (likely impact area):")
            lines += [f"- {n.get('label', n.get('id'))}: {n.get('file', n.get('path', ''))}" for n in near]
        return "\n".join(lines)


# ---- mocks (deterministic end-to-end tests, zero network) --------------------

class MockProspectProvider:
    def search_accounts(self, criteria: dict) -> list[Account]:
        return [Account(name="Acme Corp", industry="B2B SaaS", size="120",
                        technology=["kubernetes"], icp_score=92),
                Account(name="Globex", industry="Fintech", size="300",
                        technology=["aws"], icp_score=84),
                Account(name="Initech", industry="Retail", size="40", icp_score=55)]

    def get_account(self, account_id: str) -> Account | None:
        return next((a for a in self.search_accounts({}) if a.id == account_id), None)

    def search_contacts(self, account: Account, persona: str) -> list[Contact]:
        return [Contact(account=account.name, title=persona, source="mock")]

    def get_contact(self, account: Account, title: str) -> Contact | None:
        return Contact(account=account.name, title=title, source="mock")


class MockEnrichmentProvider:
    def enrich_account(self, account: Account) -> Account:
        account.funding = account.funding or "Series B ($30M)"
        account.domain = account.domain or account.name.lower().split()[0] + ".example.com"
        return account

    def enrich_contact(self, contact: Contact) -> Contact:
        return contact


class MockSignalProvider:
    def get_signals(self, account: Account) -> list[Signal]:
        if account.name == "Acme Corp":
            return [Signal(account=account.name, type="hiring", description="hiring 5 SREs", source="mock"),
                    Signal(account=account.name, type="funding", description="raised Series B last month", source="mock")]
        if account.name == "Globex":
            return [Signal(account=account.name, type="technology", description="kubernetes migration underway", source="mock")]
        return []


class MockMeetingProvider:
    def get_transcript(self, meeting: Meeting) -> str:
        return ("Prospect: The product looks good, but we need SAML before our "
                "security team approves it.\n"
                "Prospect: Also the pricing feels high for a company our size.")
