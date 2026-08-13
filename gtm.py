"""GTM orchestrator. Consumes the Phase 1 artifacts (latest ICP JSON,
prospects.json) through the provider registry and runs:

  ICP -> accounts -> enrichment -> signals -> scoring -> segmentation ->
  personalization -> drafts -> CRM (accounts/contacts/deals) -> meeting ->
  customer signals -> opportunities -> PRODUCT DECISION PROPOSAL -> stop.

It STOPS at the proposal. `product-intel decide --approve` is the only path
to an engineering task — the human-decision gate is structural, not a comment.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from events import log_event, read_events
from models import (Activity, CustomerSignal, EngineeringTask, Meeting, Message,
                    Opportunity, ProductDecision, to_dict)
from providers import registry
from providers.local import MockMeetingProvider

MIN_SCORE = 70
TIER_A = 85


def _pdir(project: str) -> Path:
    pdir = Path(__file__).parent / "intel" / project
    if not (pdir / "config.json").exists():
        raise SystemExit(f"unknown project '{project}' — run init first")
    return pdir


def _config(pdir: Path) -> dict:
    return json.loads((pdir / "config.json").read_text(encoding="utf-8"))


def load_icp_criteria(pdir: Path) -> dict:
    versions = sorted(pdir.glob("icp-v*.json"), key=lambda p: int(p.stem.split("v")[1]))
    return json.loads(versions[-1].read_text(encoding="utf-8")) if versions else {}


def score_account(account, signals, criteria: dict) -> int:
    """Deterministic, explainable scoring: pipeline fit score if the prospects
    stage produced one, otherwise criteria match; signals add recency weight."""
    score = account.icp_score
    if not score:
        score = 50
        if criteria.get("industry") and criteria["industry"].lower() in account.industry.lower():
            score += 15
        wanted = {t.lower() for t in criteria.get("technologies", [])}
        if wanted & {t.lower() for t in account.technology}:
            score += 15
    return min(100, score + 5 * len(signals))


def extract_signals(account: str, transcript: str) -> list[CustomerSignal]:
    # ponytail: keyword heuristic for the offline loop; the LLM path is the
    # `feedback` stage, whose JSON output this format matches exactly.
    signals = []
    for line in transcript.splitlines():
        low = line.lower()
        if "need" in low:
            topic = "SAML" if "saml" in low else "unclassified"
            signals.append(CustomerSignal(account=account, type="feature_request", quote=line.strip(),
                                          topic=topic,
                                          severity="deal-blocker" if "approve" in low else "important"))
        if "pricing" in low or "price" in low:
            signals.append(CustomerSignal(account=account, type="pricing", quote=line.strip(),
                                          topic="pricing", severity="important"))
    return signals


def run_gtm(project: str, transcript_file: str = "") -> dict:
    pdir = _pdir(project)
    cfg = _config(pdir)
    providers = registry(pdir, cfg)
    corr = "run_" + uuid.uuid4().hex[:8]
    workflow = providers["workflow"]

    def emit(type_, **kw):
        workflow.emit(log_event(pdir, type_, correlation_id=corr, **kw))

    criteria = load_icp_criteria(pdir)

    # 1. discovery — from the actual ICP artifact via the configured provider
    accounts = providers["prospecting"].search_accounts(criteria)
    if not accounts:  # nothing prospected yet: mock so the loop is still testable
        from providers.local import MockProspectProvider
        accounts = MockProspectProvider().search_accounts(criteria)
    for a in accounts:
        emit("account.discovered", entity_type="account", entity_id=a.id, account=a.name)

    # 2. enrichment + signals + scoring + segmentation
    qualified = []
    for a in accounts:
        a = providers["enrichment"].enrich_account(a)
        emit("account.enriched", entity_type="account", entity_id=a.id)
        signals = providers["signals"].get_signals(a)
        a.icp_score = score_account(a, signals, criteria)
        a.tier = "A" if a.icp_score >= TIER_A else "B" if a.icp_score >= MIN_SCORE else "C"
        emit("account.scored", entity_type="account", entity_id=a.id,
             score=a.icp_score, tier=a.tier, signals=[s.description for s in signals])
        if a.tier != "C":
            a.signals = signals
            qualified.append(a)

    # 3. contacts + personalized drafts + CRM (draft-only unless a human
    #    approves and the outreach provider supports sending)
    buyer_titles = criteria.get("buyer_titles", ["VP Engineering"])
    for a in qualified:
        providers["crm"].upsert_account(a)
        for c in providers["prospecting"].search_contacts(a, buyer_titles[0]):
            providers["crm"].upsert_contact(c)
            hook = a.signals[0].description if a.signals else "your work"
            msg = Message(account=a.name, contact_title=c.title, channel="email",
                          subject=f"question about {hook}",
                          body=f"[draft for human review — personalize before approving]\n"
                               f"Noticed {hook}. One question about how you handle this today...")
            providers["outreach"].create_draft(msg)
            emit("message.drafted", entity_type="account", entity_id=a.id, title=c.title)
        if a.tier == "A":
            opp = Opportunity(account=a.name, stage="contacted", source="gtm-run", probability=0.1)
            providers["crm"].create_deal(opp)
            emit("opportunity.created", entity_type="opportunity", entity_id=opp.id,
                 caused_by=a.id, account=a.name)

    # 4. meeting -> transcript -> customer signals
    all_signals, opp_by_account = [], {}
    crm_deals = json.loads((pdir / "crm.json").read_text(encoding="utf-8")).get("deals", {}) \
        if (pdir / "crm.json").exists() else {}
    for d in crm_deals.values():
        opp_by_account[d["account"]] = d
    meeting_accounts = qualified[:1]
    for a in meeting_accounts:
        meeting = Meeting(account=a.name, transcript=transcript_file,
                          date=datetime.now(timezone.utc).date().isoformat())
        provider = providers["meetings"] if transcript_file else MockMeetingProvider()
        text = provider.get_transcript(meeting)
        providers["crm"].create_activity(Activity(account=a.name, type="meeting",
                                                  summary=text[:200], date=meeting.date))
        emit("meeting.completed", entity_type="account", entity_id=a.id)
        emit("transcript.created", entity_type="account", entity_id=a.id)
        for s in extract_signals(a.name, text):
            all_signals.append((a, s))
            emit("customer_signal.detected", entity_type="account", entity_id=a.id,
                 signal=s.type, topic=s.topic, quote=s.quote)

    # 5. blockers -> opportunity impact -> DECISION PROPOSAL (then stop)
    result = {"accounts": len(accounts), "qualified": len(qualified),
              "signals": len(all_signals), "correlation_id": corr}
    blockers = [(a, s) for a, s in all_signals if s.severity == "deal-blocker"]
    if blockers:
        topic = blockers[0][1].topic
        affected, revenue = [], 0.0
        for a, s in blockers:
            deal = opp_by_account.get(a.name)
            affected.append(a.name)
            revenue += deal["amount"] if deal else 0.0
        decision = ProductDecision(
            statement=f"Build {topic}: {len(affected)} account(s) blocked "
                      f"({', '.join(affected)}), ${revenue:,.0f} pipeline affected",
            feature=topic, status="proposed",
            rationale="; ".join(s.quote for _, s in blockers),
            revenue_impact=revenue,
            opportunities=[opp_by_account[n]["id"] for n in affected if n in opp_by_account])
        proposals_path = pdir / "gtm" / "proposals.json"
        proposals_path.parent.mkdir(exist_ok=True)
        proposals = json.loads(proposals_path.read_text(encoding="utf-8")) \
            if proposals_path.exists() else []
        if not any(p["id"] == decision.id and p["status"] == "proposed" for p in proposals):
            proposals.append(to_dict(decision))
            proposals_path.write_text(json.dumps(proposals, indent=2), encoding="utf-8")
        emit("feature_request.created", entity_type="feature_request",
             entity_id=f"freq_{topic.lower()}", caused_by=blockers[0][0].id, topic=topic)
        emit("product_decision.proposed", entity_type="product_decision", entity_id=decision.id,
             caused_by=f"freq_{topic.lower()}", statement=decision.statement)
        result["proposal"] = decision.id
        print(f"\nPROPOSED (awaiting human): {decision.statement}")
        print(f"approve with: python product_intel.py decide --project {project} "
              f"--proposal {decision.id} --approve")
    print(json.dumps(result, indent=2))
    return result


def decide(project: str, proposal_id: str, approve: bool, notes: str = "") -> dict | None:
    """The human-decision gate. Only an approval here creates an engineering task."""
    pdir = _pdir(project)
    proposals_path = pdir / "gtm" / "proposals.json"
    proposals = json.loads(proposals_path.read_text(encoding="utf-8")) \
        if proposals_path.exists() else []
    match = next((p for p in proposals if p["id"] == proposal_id), None)
    if not match:
        raise SystemExit(f"no proposal '{proposal_id}' — see {proposals_path}")
    if match["status"] != "proposed":
        raise SystemExit(f"proposal already {match['status']}")

    if not approve:
        match["status"] = "rejected"
        proposals_path.write_text(json.dumps(proposals, indent=2), encoding="utf-8")
        log_event(pdir, "product_decision.rejected", entity_type="product_decision",
                  entity_id=proposal_id, notes=notes)
        print(f"rejected: {match['statement']}")
        return None

    match["status"] = "approved"
    proposals_path.write_text(json.dumps(proposals, indent=2), encoding="utf-8")
    log_event(pdir, "product_decision.approved", entity_type="product_decision",
              entity_id=proposal_id, notes=notes)

    task = EngineeringTask(
        title=f"Implement {match['feature']}",
        problem=match["statement"],
        decision=match["statement"] + (f" — {notes}" if notes else ""),
        decision_id=proposal_id,
        acceptance_criteria=[f"{match['feature']} works end to end", "existing tests still pass"],
        customer_evidence=[match["rationale"]])
    out = pdir / "gtm" / f"{task.id}.json"
    out.write_text(json.dumps(to_dict(task), indent=2), encoding="utf-8")
    log_event(pdir, "engineering_task.created", entity_type="engineering_task",
              entity_id=task.id, caused_by=proposal_id, artifact=out.name)
    print(f"approved -> {out}")
    print(f"next: python product_intel.py run engineer --project {project} "
          f"--decision \"{match['statement']}\"")
    return to_dict(task)
