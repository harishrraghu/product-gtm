# product-intel

**From idea to product to market to customer to code.** Point it at your
repository. It tells you what you actually built, who it competes with, what
the market expects, where you're behind, where you can differentiate, what it
should cost, who should buy it, which 30 companies to contact first, what to
say — and after the calls, what customers actually told you and what engineering
work that implies, as a spec a coding agent can execute.

- **Phase 1 (working today)**: founder-led, 0 → first customers, ~$0 incremental
  tool cost, one laptop, one Claude Code subscription.
- **Phase 2 (foundation in place)**: the GTM machine — same pipeline over
  provider interfaces so Apollo/Clay/CRMs/meeting tools plug in without touching
  the intelligence layer.

## How it works

Fourteen stages. Each stage is a prompt in `prompts/`; the engine is **Claude
Code headless** (`claude -p`) — it reads your repo locally, does cited web
research, and writes one markdown artifact per stage into `intel/<project>/`.
Stages that matter to machines also emit JSON (`product.json`, `prospects.json`,
feedback signal files). Every artifact feeds later stages; edit any artifact by
hand and rerun downstream.

```
product → market → competitors → matrix → pricing → strategy → roadmap
        → positioning → icp → prospects → outreach
on demand:  brief (--account)   feedback (--transcript)   engineer (--decision)
```

```
python product_intel.py init --name myproduct --repo ../my-repo --desc "one paragraph"
python product_intel.py run all --project myproduct        # core pipeline (30-60 min)
python product_intel.py run strategy --project myproduct   # rerun any single stage
python product_intel.py status --project myproduct         # which artifacts went stale
python product_intel.py run downstream --project myproduct # rerun only stale stages
python product_intel.py run brief --project myproduct --account "Acme Corp"
python product_intel.py run feedback --project myproduct --transcript call.txt
python product_intel.py run icp --project myproduct        # writes icp-v2, v3... never overwrites
python product_intel.py gtm --project myproduct            # orchestrate: ICP -> ... -> decision PROPOSAL
python product_intel.py decide --project myproduct --proposal dec_saml --approve
python product_intel.py run engineer --project myproduct --decision "Build SAML: ..."
python product_intel.py providers --project myproduct      # configured adapters per capability
python product_intel.py connectors                          # MCP servers visible to the engine
python product_intel.py events --project myproduct [--entity acct_acme-corp]
python product_intel.py trace --project myproduct --id task_implement-saml
python test_pipeline.py                                     # full offline test suite
```

### Project layout

```
intel/<project>/
  product.md + product.json      market.md        competitors.md
  matrix.md    pricing.md        strategy.md      roadmap.md
  positioning.md                 icp-v1.md, icp-v2.md, ...
  prospects.md + prospects.json  outreach.md
  accounts/001-acme.md           feedback/001-acme-call.md (+ .json)
  engineering/001-build-saml.md  gtm/  crm.json  drafts.json  events.jsonl
```

## The loop (why this exists)

```
repo → product intelligence → market → competitors → gaps → strategy →
roadmap → positioning → ICP → prospects → founder-sent outreach → meetings →
customer signals → PRODUCT DECISION (human) → engineering spec → coding agent
→ ship → back to customers
```

Three hard rules, enforced in code, not just prompts:
1. **Outreach never sends itself.** The default provider's `send()` raises
   `PermissionError`; even the SMTP adapter refuses any message a human hasn't
   set to `approved`.
2. **Feedback never becomes code directly.** The GTM orchestrator STOPS at
   `product_decision.proposed`; only `decide --approve` creates an engineering
   task, and `run engineer` refuses to run without an explicit `--decision`.
3. **The ICP is a versioned hypothesis.** Each revision must open with an
   evidence-cited changelog against the previous version.

The customer→code bridge is first-class: customer signal → **Opportunity**
(deal stage, amount, blockers) → revenue-weighted **decision proposal** →
human approval → engineering task → `run engineer` spec (which queries the
code graph for affected modules). `trace --id task_x` walks the whole chain
back to the account that caused it.

## Evidence & provenance

- Code claims carry repo paths and a status: IMPLEMENTED / PARTIAL / STUB /
  MISSING / UNKNOWN. README aspirations are never treated as shipped features.
- Web claims carry `(source: URL, retrieved: date)`; analysis is labeled
  FACT / INFERENCE / UNKNOWN; the unverifiable is marked `unverified`.
- Customer claims carry verbatim transcript quotes.
- Prospects: real companies only, confidence-rated; names/emails are never
  invented.

## Local-first / privacy

The repo is read locally by your own Claude Code session. What leaves the
machine: the stage prompts + artifact context sent to the Claude API by
`claude -p` (same trust boundary as your normal Claude Code use), and web
searches. No third-party GTM service sees your code. Artifacts contain no
secrets by construction — don't paste credentials into descriptions or
transcripts.

## Tool decisions

Every license below was verified against the actual repository LICENSE file or
GitHub API on **2026-08-12** — not from memory. Classes: TRUE OPEN SOURCE /
OPEN CORE / SOURCE AVAILABLE / FREE TIER.

| Capability | Selected | License (verified) | Class | Why |
|---|---|---|---|---|
| Intelligence engine | Claude Code headless (`claude -p`) | your existing subscription | — | Reads repos, cited web research, MCP-native; zero new infra |
| Code intelligence | **Codebase-Memory** ([DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp)) | MIT | TRUE OSS | 158 languages, LSP-grade type resolution, published benchmark (~10x token reduction, arXiv 2603.27277), static binary, MCP (15 tools) |
| Multimodal corpus graph | **Graphify** ([Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify)) | Apache-2.0 | TRUE OSS | Complementary, not competing: ingests docs/PDFs/images/recordings into one graph — the market-research corpus; already integrated (drop `graphify-out/` in the repo) |
| Web extraction | trafilatura | Apache-2.0 | TRUE OSS | One function call for static pages (90% of research) |
| JS-heavy crawling | Crawl4AI | Apache-2.0 | TRUE OSS | Only when trafilatura can't |
| Browser automation | Playwright (+ official MCP) | Apache-2.0 | TRUE OSS | Microsoft-maintained, safest base |
| Extra search | ddgs | MIT | TRUE OSS | Zero infra; note: 3 months stale, engine-breakage risk |
| CRM (Phase 2) | Twenty | AGPL-3.0 + EE files | OPEN CORE | Its API exception lets this CLI stay independent; EspoCRM (AGPL) as fallback |
| Analytics (Phase 2) | PostHog MIT core (+ official MCP) | MIT core, `/ee` proprietary | OPEN CORE | Self-host hobby Docker; avoid `/ee` in production without a sub |
| Meeting capture | Meetily (local desktop) / Vexa (meeting bots) / faster-whisper (raw ASR) | MIT / Apache-2.0 / MIT | TRUE OSS | All local; pick by whether you need a bot in the call |
| Workflow automation (Phase 2) | **Activepieces** (MIT core) | MIT core, `/ee` proprietary | OPEN CORE | The only automation option whose core is genuinely redistributable |
| Scheduling | any — see warning | — | — | **Cal.com went closed-source (Apr 2026)**; the MIT `cal.diy` community edition lost Workflows/Routing Forms/SAML. Use cal.diy for plain booking only |
| Prospect data | public web first; Apollo free tier manually | proprietary free tier | FREE TIER | Never a dependency — isolated behind `ProspectProvider` |

**Rejected, and why:**
- **n8n** — Sustainable Use License restricts to *internal/non-commercial* use; a hard blocker for anything distributed with this project. Fine for your own private GTM ops.
- **Nango** — Elastic License 2.0 (no managed-service resale); revisit only when Phase 2 needs managed OAuth for end-users' accounts, self-hosted.
- **Composio** — MIT SDK, but the toolkit/auth platform is their cloud; fails local-first at $0.
- **Windmill** — capable, but AGPL + enterprise-flagged code, and the CE Docker image bundles non-public code; Activepieces is cleaner.
- **SearXNG** — AGPL is fine self-hosted, but running a metasearch engine to find pricing pages is infrastructure for its own sake; Claude WebSearch + ddgs suffice.
- **Apify** — useful actors, but a paid platform at the center of a $0 pipeline; use only ad hoc.

## Phase 2: how to extend

**Switch providers per project** — edit `intel/<project>/config.json`:
```json
"providers": {"prospecting": "apollo", "enrichment": "clay", "crm": "twenty",
              "outreach": "smtp", "meetings": "vexa", "analytics": "posthog",
              "workflow": "webhook"}
```
Shipped adapters and their env vars: `apollo` (APOLLO_API_KEY), `clay`
(CLAY_WEBHOOK_URL), `twenty` (TWENTY_BASE_URL, TWENTY_API_KEY), `hubspot`
(HUBSPOT_TOKEN), `smtp` (SMTP_HOST/USER/PASSWORD — sends via YOUR mailbox,
approved messages only), `vexa` (VEXA_BASE_URL, VEXA_API_KEY), `posthog`
(POSTHOG_API_KEY), `webhook` (config `webhook_url` — POSTs every event to a
workflow engine trigger, e.g. Activepieces). A selected adapter with missing
credentials fails loudly at startup, never silently.

**Add a provider**: implement one protocol from `providers/base.py` mapping the
vendor's schema into `models.py` entities; register it in
`providers/__init__.py` `IMPLEMENTATIONS`. The orchestrator and all stages are
unchanged.

**Machine artifacts are schema-validated**: `schemas/*.schema.json` checks
every extracted JSON block (product model statuses, prospect fields, feedback
signal enums, ICP criteria); violations are warnings in the artifact event, not
silent corruption.

**Add an MCP server**: none of this repo's code needs changing — add the server
to your Claude Code config (`claude mcp add ...`) and the pipeline stages can
use its tools; grant them via `TOOLS` in `product_intel.py` when needed.

**Apollo (free tier, manual)**: use it to verify buyer contacts for the top
prospects the pipeline found; paste results into `accounts/` briefs. Make it
programmatic later by writing an `ApolloProspectProvider`.

**Clay / HubSpot / Twenty / Attio**: Phase 2 adapters behind
`EnrichmentProvider` / `CRMProvider`. `FileCRMProvider` (crm.json) is the
reference implementation of the contract.

**Customer feedback → engineering work**: transcript → `run feedback` →
proposed decision statements → founder approves one → `run engineer --decision
"..."` → `engineering/NNN-*.md` → hand that file to Claude Code/Codex.

## Design rules

1. Artifacts are markdown; JSON is generated alongside for machines.
2. Evidence or it didn't happen.
3. Human sends every message; human makes every product decision.
4. Providers are replaceable; entities (`models.py`) and prompts are the product.
5. No database, queue, or framework until a demonstrated requirement forces it.
