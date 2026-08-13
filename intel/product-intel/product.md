## What it does
`product-intel` is an AI-powered go-to-market orchestrator that analyzes a codebase to automatically derive product positioning, competitor intelligence, and ideal customer profiles. It connects these insights to an executable workflow that discovers prospects, evaluates customer feedback from meetings, and outputs validated product decisions that translate directly into engineering specifications for coding agents.

## Core capability
Automated Go-To-Market orchestration bridging local repository code to customer signals and actionable engineering tasks.

## Target user & personas
Technical founders, early-stage product engineers, and solo founders looking to align product development with market feedback without establishing heavy external tooling infrastructure.

## Capabilities & features

* **Core Pipeline Orchestration**
  * Stage execution — `core`, IMPLEMENTED (`product_intel.py`)
  * AI harness integration (`claude -p`, `agy`) — `integration`, IMPLEMENTED (`product_intel.py`)
  * Dependency freshness tracking — `infrastructure`, IMPLEMENTED (`product_intel.py`)
  * Schema-validated machine artifacts — `infrastructure`, IMPLEMENTED (`validate.py`)
* **Go-To-Market Execution**
  * Account scoring & segmentation — `core`, IMPLEMENTED (`gtm.py`)
  * Draft personalized messaging — `core`, IMPLEMENTED (`gtm.py`)
  * Transcript signal extraction — `core`, IMPLEMENTED (`gtm.py`)
  * CRM deal management — `supporting`, IMPLEMENTED (`gtm.py`)
  * Product decision gating — `enterprise`, IMPLEMENTED (`gtm.py`)
  * Engineering task creation — `core`, IMPLEMENTED (`gtm.py`)
* **Integrations Framework**
  * Provider registry system — `infrastructure`, IMPLEMENTED (`providers/base.py`)
  * CRM Integrations (HubSpot, Twenty) — `integration`, IMPLEMENTED (`providers/hubspot.py`, `providers/twenty.py`)
  * Prospecting Integrations (Apollo, Clay) — `integration`, IMPLEMENTED (`providers/apollo.py`, `providers/clay.py`)
  * Model Context Protocol (MCP) compatibility — `integration`, IMPLEMENTED (`product_intel.py`)
* **Automated Outreach**
  * Self-driving email outreach — `enterprise`, MISSING (Explicitly blocked by design in `README.md` and codebase)

## Integrations
Apollo, Clay, HubSpot, Twenty, SMTP, Vexa, PostHog, webhook/Activepieces, Claude Code, Agy, and any MCP server.

## Deployment model
A CLI tool that runs locally against a codebase directory, utilizing file-backed storage for data and requiring only provider API keys and an AI engine (like Claude Code or AGY) to operate.

## Differentiators (candidate)
- **Structural human-in-the-loop decision gate:** The system refuses to auto-generate engineering tasks from feedback without explicit human approval (`decide --approve`), turning a policy into an architectural rule.
- **Versioned ICP hypothesis:** The Ideal Customer Profile is treated as a versioned artifact (like code) that requires evidence-cited changelogs on top of the previous iteration instead of regenerating from scratch.
- **Zero-DB local-first workflow:** Connects complex sales loops to engineering outcomes entirely over local markdown files, JSON artifacts, and stateless provider interfaces.

## Limitations
- **No background service layer:** The GTM loop and staging require manual CLI invocation and have no persistent scheduling infrastructure.
- **Rudimentary offline parsing:** The local `extract_signals` method relies on shallow keyword heuristics (`"need"`, `"pricing"`) when not passing through the AI evaluation stages.
- **Data fragmentation:** It relies purely on the local filesystem and abstract representations, which could scale poorly if managing thousands of contacts or massive datasets without a real database.

```json
{
  "name": "product-intel",
  "core_capability": "Automated Go-To-Market orchestration bridging local repository code to customer signals and engineering tasks.",
  "target_user": "Technical founders, product engineers, solo founders",
  "buyer": "Founders, early-stage startups",
  "deployment": "CLI tool running locally",
  "capabilities": [
    {
      "name": "Core Pipeline Orchestration",
      "kind": "core",
      "status": "IMPLEMENTED",
      "evidence": [
        "product_intel.py",
        "validate.py"
      ],
      "features": [
        "Stage execution",
        "Dependency freshness tracking",
        "Schema-validated machine artifacts"
      ]
    },
    {
      "name": "AI harness integration",
      "kind": "integration",
      "status": "IMPLEMENTED",
      "evidence": [
        "product_intel.py"
      ],
      "features": [
        "claude -p support",
        "agy support"
      ]
    },
    {
      "name": "Go-To-Market Execution",
      "kind": "core",
      "status": "IMPLEMENTED",
      "evidence": [
        "gtm.py",
        "models.py"
      ],
      "features": [
        "Account scoring & segmentation",
        "Transcript signal extraction",
        "Draft personalized messaging",
        "Engineering task creation"
      ]
    },
    {
      "name": "Product decision gating",
      "kind": "enterprise",
      "status": "IMPLEMENTED",
      "evidence": [
        "gtm.py"
      ],
      "features": [
        "Human approval requirement",
        "Feature request aggregation"
      ]
    },
    {
      "name": "CRM deal management",
      "kind": "supporting",
      "status": "IMPLEMENTED",
      "evidence": [
        "gtm.py",
        "providers/base.py"
      ],
      "features": [
        "Opportunity tracking",
        "Deal progression"
      ]
    },
    {
      "name": "Integrations Framework",
      "kind": "infrastructure",
      "status": "IMPLEMENTED",
      "evidence": [
        "providers/__init__.py",
        "providers/base.py"
      ],
      "features": [
        "Provider registry system",
        "Local provider mocks"
      ]
    },
    {
      "name": "Vendor Integrations",
      "kind": "integration",
      "status": "IMPLEMENTED",
      "evidence": [
        "providers/hubspot.py",
        "providers/twenty.py",
        "providers/apollo.py",
        "providers/clay.py",
        "product_intel.py"
      ],
      "features": [
        "CRM Integrations",
        "Prospecting Integrations",
        "Model Context Protocol (MCP) compatibility"
      ]
    },
    {
      "name": "Self-driving outreach",
      "kind": "enterprise",
      "status": "MISSING",
      "evidence": [
        "README.md"
      ],
      "features": [
        "Automated sending of sales emails"
      ]
    }
  ],
  "integrations": [
    "Apollo",
    "Clay",
    "HubSpot",
    "Twenty",
    "SMTP",
    "Vexa",
    "PostHog",
    "Webhook/Activepieces",
    "Claude Code",
    "Agy",
    "MCP"
  ],
  "differentiators": [
    "Structural human-in-the-loop decision gate before engineering task creation",
    "ICP as a versioned, cited hypothesis",
    "Zero-DB local-first file-backed workflow"
  ],
  "limitations": [
    "Relies entirely on the local filesystem (no persistence DB)",
    "No background scheduling mechanism",
    "Local signal extraction employs rudimentary keyword heuristics",
    "Refuses to auto-send message drafts by design"
  ]
}
```
