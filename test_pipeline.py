"""Pipeline + Phase 2 checks — no network, no paid APIs. Run: python test_pipeline.py"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from product_intel import (STAGES, CORE_PIPELINE, PROMPTS, compose_prompt,
                           extract_json, output_path, project_dir, record_meta,
                           stale_stages)

# --- stage graph: every stage has a prompt, every dep is an earlier stage ----
seen = set()
for stage, deps in STAGES.items():
    assert (PROMPTS / f"{stage}.md").exists(), f"missing prompt for {stage}"
    for d in deps:
        assert d in seen, f"{stage} depends on {d} which isn't an earlier stage"
    seen.add(stage)
assert CORE_PIPELINE.index("strategy") == CORE_PIPELINE.index("pricing") + 1

# --- init + compose ----------------------------------------------------------
name = "_selftest"
pdir = project_dir(name)
shutil.rmtree(pdir, ignore_errors=True)
subprocess.run([sys.executable, "product_intel.py", "init", "--name", name,
                "--repo", ".", "--desc", "test product"],
               check=True, cwd=Path(__file__).parent, capture_output=True)
assert "test product" in compose_prompt(name, "product")
try:
    compose_prompt(name, "market")
    raise AssertionError("market should require product artifact")
except SystemExit:
    pass
(pdir / "product.md").write_text("stub profile", encoding="utf-8")
assert "stub profile" in compose_prompt(name, "market")

# --- ICP versioning: never overwrites, previous version feeds the next -------
assert output_path(pdir, "icp").name == "icp-v1.md"
(pdir / "icp-v1.md").write_text("icp one", encoding="utf-8")
assert output_path(pdir, "icp").name == "icp-v2.md"
for dep in ["market", "positioning", "pricing", "strategy"]:
    (pdir / f"{dep}.md").write_text(f"stub {dep}", encoding="utf-8")
assert "previous ICP (icp-v1)" in compose_prompt(name, "icp")

# --- foldered stages never overwrite -------------------------------------------
p1 = output_path(pdir, "feedback", "Acme call")
p1.write_text("x", encoding="utf-8")
p2 = output_path(pdir, "feedback", "Acme call")
assert p1 != p2 and "acme-call" in p1.name
shutil.rmtree(pdir / "feedback")

# --- engineer: requires decision via CLI; includes product.json + code graph ---
r = subprocess.run([sys.executable, "product_intel.py", "run", "engineer", "--project", name],
                   cwd=Path(__file__).parent, capture_output=True, text=True)
assert r.returncode != 0 and "decision" in (r.stdout + r.stderr)
(pdir / "roadmap.md").write_text("stub roadmap", encoding="utf-8")
(pdir / "product.json").write_text(json.dumps(
    {"name": "t", "core_capability": "x", "capabilities": []}), encoding="utf-8")
ep = compose_prompt(name, "engineer", "# Product decision\nBuild SAML")
assert "stub roadmap" in ep and "product model" in ep

# --- staleness: changing an upstream artifact flags downstream ----------------
record_meta(pdir, "market")
assert stale_stages(name) == {}
(pdir / "product.md").write_text("CHANGED product profile", encoding="utf-8")
stale = stale_stages(name)
assert "market" in stale and stale["market"] == ["product"]

# --- json extraction + schema validation ---------------------------------------
md = pdir / "feedback_test.md"
md.write_text('```json\n[{"type": "feature_request", "quote": "q", "topic": "SAML"}]\n```',
              encoding="utf-8")
out, errors = extract_json(md, "feedback")
assert out and not errors
md.write_text('```json\n[{"type": "nonsense", "quote": "q"}]\n```', encoding="utf-8")
out, errors = extract_json(md, "feedback")
assert out and errors, "bad enum + missing topic must produce schema errors"
md.write_text("no json", encoding="utf-8")
assert extract_json(md, "feedback") == (None, [])

from validate import validate_stage
assert validate_stage("product", {"name": "x", "core_capability": "y",
                                  "capabilities": [{"name": "auth", "status": "IMPLEMENTED"}]}) == []
assert validate_stage("product", {"name": "x", "core_capability": "y",
                                  "capabilities": [{"name": "auth", "status": "SHIPPED"}]})

# --- events: ids, entity refs, correlation, trace --------------------------------
from events import log_event, read_events, trace
e1 = log_event(pdir, "account.discovered", entity_type="account", entity_id="acct_x",
               correlation_id="run_1")
e2 = log_event(pdir, "task.created", entity_type="task", entity_id="task_y",
               caused_by="acct_x", correlation_id="run_1")
assert e1["id"].startswith("evt_") and e1["correlation_id"] == "run_1"
chain = trace(pdir, "task_y")
assert [e["entity_id"] for e in chain] == ["acct_x", "task_y"], "trace must follow caused_by"

# --- models: Signal vs enrichment separation, Opportunity, ids -------------------
from models import Account, Contact, Message, Opportunity, Signal
acc = Account(name="Acme Corp")
assert acc.id == "acct_acme-corp"
opp = Opportunity(account="Acme Corp", amount=50000, blockers=["SAML"])
assert opp.id.startswith("opp_") and opp.stage == "prospect"

# --- provider registry: config-driven, unknown name fails clearly ----------------
from providers import ProviderNotConfigured, registry, selection
sel = selection({"providers": {"crm": "hubspot"}})
assert sel["crm"] == "hubspot" and sel["outreach"] == "draft"
providers = registry(pdir, {})
assert type(providers["outreach"]).__name__ == "DraftOnlyOutreachProvider"
try:
    registry(pdir, {"providers": {"crm": "salesforce"}})
    raise AssertionError("unknown provider must fail")
except ProviderNotConfigured:
    pass
# real adapters fail clearly without credentials, not silently
try:
    registry(pdir, {"providers": {"prospecting": "apollo"}})
    raise AssertionError("apollo without APOLLO_API_KEY must fail")
except ProviderNotConfigured as e:
    assert "APOLLO_API_KEY" in str(e)

# --- CRM full contract -------------------------------------------------------------
crm = providers["crm"]
crm.upsert_account(acc)
crm.upsert_contact(Contact(account=acc.name, title="VP Engineering"))
crm.upsert_contact(Contact(account=acc.name, title="VP Engineering"))  # dedup
crm.create_deal(opp)
crm.create_note(acc.name, "met at kubecon")
crm.create_task(acc.name, "send follow-up")
data = json.loads((pdir / "crm.json").read_text())
assert acc.name in data["accounts"] and len(data["contacts"]) == 1
assert crm.get_deal(opp.id)["amount"] == 50000 and len(data["notes"]) == 1

# --- outreach: draft-only blocks send; smtp blocks unapproved ---------------------
out_p = providers["outreach"]
msg = out_p.create_draft(Message(account="Acme Corp", contact_title="VP", channel="email", body="hi"))
try:
    out_p.send(msg)
    raise AssertionError("draft-only send must be blocked")
except PermissionError:
    pass
from providers.smtp_outreach import SmtpOutreachProvider
try:
    SmtpOutreachProvider(pdir).send(msg)  # status == draft
    raise AssertionError("smtp must refuse unapproved messages")
except PermissionError:
    pass

# --- webhook workflow formats a real POST (opener injected, no network) -----------
from providers.webhook import WebhookWorkflowProvider
sent = {}
class FakeResp:
    def read(self): return b"{}"
    def __enter__(self): return self
    def __exit__(self, *a): pass
def fake_opener(req, timeout=0):
    sent["url"], sent["body"] = req.full_url, json.loads(req.data)
    return FakeResp()
WebhookWorkflowProvider("http://localhost/hook", opener=fake_opener).emit({"type": "t.e"})
assert sent["url"].endswith("/hook") and sent["body"]["type"] == "t.e"

# --- code-graph query over a fake graphify output ----------------------------------
from providers.local import GraphifyCodeIntelligence
gdir = pdir / "graphify-out"
gdir.mkdir()
gdir.joinpath("graph.json").write_text(json.dumps({
    "nodes": [{"id": "n1", "label": "oauth_login", "type": "function", "file": "auth/oauth.py"},
              {"id": "n2", "label": "session_store", "type": "class", "file": "auth/session.py"},
              {"id": "n3", "label": "csv_export", "type": "function", "file": "export.py"}],
    "edges": [{"source": "n1", "target": "n2"}]}), encoding="utf-8")
hits = GraphifyCodeIntelligence().query(pdir, "add SAML to the oauth authentication flow")
assert "auth/oauth.py" in hits and "session" in hits and "csv_export" not in hits

# --- GTM: consumes real artifacts, STOPS at proposal (the human gate) ---------------
from gtm import decide, run_gtm
(pdir / "icp-v1.json").write_text(json.dumps(
    {"industry": "B2B SaaS", "technologies": ["kubernetes"],
     "buyer_titles": ["VP Engineering"]}), encoding="utf-8")
(pdir / "prospects.json").write_text(json.dumps([
    {"company": "Acme Corp", "fit": 92, "buyer_title": "VP Engineering",
     "signals": ["hiring SREs", "Series B"], "sources": ["http://x"]},
    {"company": "Initech", "fit": 40, "signals": []}]), encoding="utf-8")
result = run_gtm(name)
assert result["accounts"] == 2 and result["qualified"] == 1, "tier C must be filtered"
assert "proposal" in result
tasks_before = list((pdir / "gtm").glob("task_*.json"))
assert not tasks_before, "NO engineering task may exist before human approval"
types = [e["type"] for e in read_events(pdir)]
assert "product_decision.proposed" in types and "engineering_task.created" not in types
assert "opportunity.created" in types and "meeting.completed" in types

# reject leaves no task; approve creates it with provenance
proposals = json.loads((pdir / "gtm" / "proposals.json").read_text())
pid = proposals[-1]["id"]
task = decide(name, pid, approve=True, notes="confirmed with 2 customers")
assert task["decision_id"] == pid and (pdir / "gtm" / f"{task['id']}.json").exists()
types = [e["type"] for e in read_events(pdir)]
assert types.index("product_decision.approved") < types.index("engineering_task.created")
chain = trace(pdir, task["id"])
assert any(e["entity_id"] == pid for e in chain), "task must trace back to its decision"
try:
    decide(name, pid, approve=True)
    raise AssertionError("double-approval must fail")
except SystemExit:
    pass

# revenue impact aggregation reached the proposal
assert "pipeline affected" in proposals[-1]["statement"]

shutil.rmtree(pdir)
print("ok — pipeline, versioning, staleness, schemas, events/trace, providers, "
      "decision gate, GTM loop all pass")
