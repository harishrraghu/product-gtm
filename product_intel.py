#!/usr/bin/env python3
"""product-intel: repo -> product intelligence -> market -> ICP -> first customers -> code.

Each stage is a prompt template in prompts/. The engine is `claude -p`
(Claude Code headless). Artifacts: markdown for humans, JSON (schema-validated)
for machines, in intel/<project>/. Providers (providers/) are the Phase 2 seam;
gtm.py orchestrates them; every step lands in events.jsonl with provenance.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from events import log_event, read_events, trace
from validate import validate_stage

HERE = Path(__file__).parent
PROMPTS = HERE / "prompts"

# stage -> artifacts it needs from earlier stages
STAGES = {
    "product":     [],
    "market":      ["product"],
    "competitors": ["product", "market"],
    "matrix":      ["product", "competitors"],
    "pricing":     ["product", "competitors", "matrix"],
    "strategy":    ["product", "market", "matrix", "pricing"],
    "roadmap":     ["product", "matrix", "pricing", "strategy"],
    "positioning": ["product", "matrix", "strategy", "roadmap"],
    "icp":         ["product", "market", "positioning", "pricing", "strategy"],
    "prospects":   ["product", "icp", "positioning"],
    "outreach":    ["icp", "positioning", "prospects"],
    "brief":       ["product", "icp", "positioning", "matrix"],   # needs --account
    "feedback":    ["product", "icp", "roadmap"],                 # needs --transcript
    "engineer":    ["product", "roadmap", "feedback"],            # needs --decision
}

CORE_PIPELINE = ["product", "market", "competitors", "matrix", "pricing", "strategy",
                 "roadmap", "positioning", "icp", "prospects", "outreach"]

TOOLS = "Read,Glob,Grep,WebSearch,WebFetch"
JSON_BLOCK = re.compile(r"```json\s*\n(.*?)\n```", re.DOTALL)


def project_dir(name: str) -> Path:
    return HERE / "intel" / name


def detect_harness() -> str:
    if "AGY_SESSION" in os.environ or shutil.which("agy"):
        return "agy"
    if shutil.which("claude"):
        return "claude"
    return "claude"


def load_config(name: str) -> dict:
    return json.loads((project_dir(name) / "config.json").read_text(encoding="utf-8"))


def latest_icp(pdir: Path) -> Path | None:
    versions = sorted(pdir.glob("icp-v*.md"), key=lambda p: int(p.stem.split("v")[1]))
    return versions[-1] if versions else None


def artifact_text(pdir: Path, dep: str) -> str | None:
    """Resolve a dependency to text. icp = latest version; feedback = all meetings."""
    if dep == "icp":
        p = latest_icp(pdir)
        return p.read_text(encoding="utf-8") if p else None
    if dep == "feedback":
        files = sorted((pdir / "feedback").glob("*.md")) if (pdir / "feedback").exists() else []
        return "\n\n---\n\n".join(f.read_text(encoding="utf-8") for f in files) or None
    p = pdir / f"{dep}.md"
    return p.read_text(encoding="utf-8") if p.exists() else None


def _hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _meta(pdir: Path) -> dict:
    p = pdir / ".meta.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def record_meta(pdir: Path, stage: str) -> None:
    meta = _meta(pdir)
    meta[stage] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "deps": {d: _hash(artifact_text(pdir, d) or "") for d in STAGES[stage]},
    }
    (pdir / ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def stale_stages(name: str) -> dict[str, list[str]]:
    """stage -> list of deps whose content changed since the stage last ran."""
    pdir = project_dir(name)
    meta = _meta(pdir)
    stale = {}
    for stage, deps in STAGES.items():
        if stage not in meta:
            continue
        changed = [d for d in deps
                   if artifact_text(pdir, d) is not None
                   and meta[stage]["deps"].get(d) != _hash(artifact_text(pdir, d))]
        if changed:
            stale[stage] = changed
    return stale


def output_path(pdir: Path, stage: str, hint: str = "") -> Path:
    """Where a stage's markdown lands. Versioned/foldered stages never overwrite."""
    if stage == "icp":
        prev = latest_icp(pdir)
        n = int(prev.stem.split("v")[1]) + 1 if prev else 1
        return pdir / f"icp-v{n}.md"
    if stage in ("feedback", "engineer", "brief"):
        folder = {"feedback": "feedback", "engineer": "engineering", "brief": "accounts"}[stage]
        d = pdir / folder
        d.mkdir(exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", hint.lower()).strip("-")[:40] or stage
        n = len(list(d.glob("*.md"))) + 1
        return d / f"{n:03d}-{slug}.md"
    return pdir / f"{stage}.md"


def compose_prompt(name: str, stage: str, extra: str = "") -> str:
    cfg = load_config(name)
    pdir = project_dir(name)
    prompt = (PROMPTS / f"{stage}.md").read_text(encoding="utf-8")

    context = [f"# Product\nName: {cfg['name']}\nRepo: {cfg['repo']}\nDescription: {cfg['description']}"]
    for dep in STAGES[stage]:
        text = artifact_text(pdir, dep)
        if text is None:
            if dep == "feedback" and stage == "engineer":
                continue  # a decision can predate any recorded meeting
            sys.exit(f"missing artifact '{dep}' — run: product_intel.py run {dep} --project {name}")
        context.append(f"# Artifact: {dep}\n{text}")

    if stage == "icp":  # version on top of the previous hypothesis, never from scratch
        prev = latest_icp(pdir)
        if prev:
            context.append(f"# Artifact: previous ICP ({prev.stem})\n{prev.read_text(encoding='utf-8')}")

    if stage in ("product", "engineer"):  # code graph, when the user ran /graphify on the repo
        from providers.local import GraphifyCodeIntelligence
        code_intel = GraphifyCodeIntelligence()
        repo = Path(cfg["repo"])
        if stage == "product":
            report = code_intel.describe(repo)
            if report:
                context.append("# Artifact: code knowledge graph (graphify)\n" + report[:30000])
        else:
            product_json = pdir / "product.json"
            if product_json.exists():  # capability -> code location mapping
                context.append("# Artifact: product model (capabilities with code evidence)\n"
                               + product_json.read_text(encoding="utf-8"))
            hits = code_intel.query(repo, extra)
            if hits:
                context.append("# Artifact: code-graph impact query\n" + hits)

    if extra:
        context.append(extra)

    return prompt + "\n\n---\nCONTEXT:\n\n" + "\n\n".join(context)


def extract_json(md_path: Path, stage: str = "") -> tuple[Path | None, list[str]]:
    """Pull the last fenced json block into <name>.json, schema-validated."""
    blocks = JSON_BLOCK.findall(md_path.read_text(encoding="utf-8"))
    if not blocks:
        return None, []
    try:
        data = json.loads(blocks[-1])
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON in {md_path.name}: {e}"]
    errors = validate_stage(stage, data)
    out = md_path.with_suffix(".json")
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return out, errors


def run_stage(name: str, stage: str, extra: str = "", hint: str = "", dry: bool = False, harness: str = "auto") -> None:
    cfg = load_config(name)
    prompt = compose_prompt(name, stage, extra)
    if dry:
        print(prompt)
        return
        
    if harness == "auto":
        harness = detect_harness()

    if harness == "claude":
        cmd = ["claude", "-p", prompt, "--allowedTools", TOOLS, "--add-dir", cfg["repo"]]
    elif harness == "agy":
        cmd = ["agy", "-p", prompt, "--add-dir", cfg["repo"]]
    else:
        cmd = [harness, "-p", prompt]

    print(f"[{stage}] running (this calls {cmd[0]} -p, may take a few minutes)...")
    result = subprocess.run(
        cmd,
        capture_output=True, text=True, encoding="utf-8", shell=False,
    )
    if result.returncode != 0:
        sys.exit(f"[{stage}] {cmd[0]} failed:\n{result.stderr}")
    pdir = project_dir(name)
    out = output_path(pdir, stage, hint)
    out.write_text(result.stdout, encoding="utf-8")
    j, errors = extract_json(out, stage)
    for e in errors:
        print(f"[{stage}] schema warning: {e}")
    record_meta(pdir, stage)
    log_event(pdir, f"{stage}.completed", entity_type="artifact", entity_id=out.name,
              json=j.name if j else None, schema_valid=not errors)
    print(f"[{stage}] wrote {out}" + (f" (+ {j.name})" if j else ""))
    stale = stale_stages(name)
    if stale:
        print(f"[{stage}] [!] now stale: {', '.join(sorted(stale))} "
              f"(run: product_intel.py run downstream --project {name})")


def main() -> None:
    ap = argparse.ArgumentParser(prog="product-intel")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="register a project")
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--repo", required=True, help="path to the codebase")
    p_init.add_argument("--desc", default="", help="one-paragraph product description")

    p_run = sub.add_parser("run", help="run a stage, 'all', or 'downstream' (stale stages)")
    p_run.add_argument("stage", choices=list(STAGES) + ["all", "downstream"])
    p_run.add_argument("--project", required=True)
    p_run.add_argument("--account", default="", help="target account (brief stage)")
    p_run.add_argument("--transcript", default="", help="meeting transcript file (feedback stage)")
    p_run.add_argument("--decision", default="", help="product decision statement (engineer stage)")
    p_run.add_argument("--dry-run", action="store_true", help="print composed prompt, don't call AI harness")
    p_run.add_argument("--harness", default="auto", help="Which AI CLI harness to use (auto, claude, agy, etc)")

    p_status = sub.add_parser("status", help="artifact freshness for a project")
    p_status.add_argument("--project", required=True)

    p_prov = sub.add_parser("providers", help="show configured providers")
    p_prov.add_argument("--project", default="")

    sub.add_parser("connectors", help="list MCP servers visible to the engine")

    p_cfgc = sub.add_parser("config", help="print a project's config")
    p_cfgc.add_argument("--project", required=True)

    p_gtm = sub.add_parser("gtm", help="run the GTM orchestrator (stops at decision proposal)")
    p_gtm.add_argument("--project", required=True)
    p_gtm.add_argument("--transcript", default="", help="real meeting transcript file")

    p_dec = sub.add_parser("decide", help="approve/reject a proposed product decision")
    p_dec.add_argument("--project", required=True)
    p_dec.add_argument("--proposal", required=True)
    group = p_dec.add_mutually_exclusive_group(required=True)
    group.add_argument("--approve", action="store_true")
    group.add_argument("--reject", action="store_true")
    p_dec.add_argument("--notes", default="")

    p_ev = sub.add_parser("events", help="print the project event log")
    p_ev.add_argument("--project", required=True)
    p_ev.add_argument("--entity", default="", help="filter by entity id")

    p_tr = sub.add_parser("trace", help="provenance chain for an entity (task -> ... -> account)")
    p_tr.add_argument("--project", required=True)
    p_tr.add_argument("--id", required=True)

    args = ap.parse_args()

    if args.cmd == "init":
        pdir = project_dir(args.name)
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "config.json").write_text(json.dumps(
            {"name": args.name, "repo": str(Path(args.repo).resolve()),
             "description": args.desc, "providers": {}},
            indent=2), encoding="utf-8")
        print(f"initialized {pdir}\nnext: python product_intel.py run all --project {args.name}")
        return

    if args.cmd == "status":
        stale = stale_stages(args.project)
        meta = _meta(project_dir(args.project))
        for stage in STAGES:
            if stage in meta:
                mark = f"[!] stale (changed: {', '.join(stale[stage])})" if stage in stale else "[OK] fresh"
                print(f"{stage:12} {mark}")
        if stale:
            print(f"\nrun: python product_intel.py run downstream --project {args.project}")
        return

    if args.cmd == "providers":
        from providers import selection
        cfg = load_config(args.project) if args.project else {}
        for capability, impl in selection(cfg).items():
            print(f"{capability:18} {impl}")
        return

    if args.cmd == "connectors":
        from providers.mcp import ToolRegistry
        servers = ToolRegistry().discover()
        if not servers:
            print("no MCP servers found (add with: claude mcp add <name> ...)")
        for s in servers:
            print(f"{'●' if s['connected'] else '○'} {s['name']:20} {s['detail']}")
        return

    if args.cmd == "config":
        print(json.dumps(load_config(args.project), indent=2))
        return

    if args.cmd == "gtm":
        from gtm import run_gtm
        run_gtm(args.project, args.transcript)
        return

    if args.cmd == "decide":
        from gtm import decide
        decide(args.project, args.proposal, approve=args.approve, notes=args.notes)
        return

    if args.cmd == "events":
        for e in read_events(project_dir(args.project)):
            if args.entity and e.get("entity_id") != args.entity:
                continue
            print(f"{e['ts']}  {e['type']:26} {e.get('entity_id', ''):24} {json.dumps(e.get('data', {}))}")
        return

    if args.cmd == "trace":
        chain = trace(project_dir(args.project), args.id)
        if not chain:
            print(f"no events for entity '{args.id}'")
        for e in chain:
            arrow = f" <- caused_by {e['caused_by']}" if e.get("caused_by") else ""
            print(f"{e['ts']}  {e['type']:26} {e.get('entity_id', '')}{arrow}")
        return

    # cmd == run
    extra, hint = "", ""
    if args.stage == "brief":
        if not args.account:
            sys.exit("brief needs --account")
        extra, hint = f"# Target account\n{args.account}", args.account
    if args.stage == "feedback":
        if not args.transcript:
            sys.exit("feedback needs --transcript <file>")
        extra = "# Meeting transcript\n" + Path(args.transcript).read_text(encoding="utf-8")
        hint = Path(args.transcript).stem
    if args.stage == "engineer":
        if not args.decision:
            sys.exit("engineer needs --decision \"<what was decided and why>\" — feedback never "
                     "becomes code without an explicit product decision "
                     "(propose/approve one via: gtm + decide)")
        extra, hint = f"# Product decision\n{args.decision}", args.decision

    if args.stage == "all":
        for stage in CORE_PIPELINE:  # brief/feedback/engineer are per-account/meeting/decision
            run_stage(args.project, stage, dry=args.dry_run, harness=args.harness)
    elif args.stage == "downstream":
        stale = stale_stages(args.project)
        todo = [s for s in CORE_PIPELINE if s in stale]
        if not todo:
            print("nothing stale")
        for stage in todo:
            run_stage(args.project, stage, dry=args.dry_run, harness=args.harness)
    else:
        run_stage(args.project, args.stage, extra, hint, dry=args.dry_run, harness=args.harness)


if __name__ == "__main__":
    main()
