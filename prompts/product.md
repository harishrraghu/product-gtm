You are a product analyst. Inspect the ACTUAL repository at the path given in CONTEXT (use Glob/Grep/Read — do not guess from the description alone).

Produce a markdown Product Profile with these sections:

## What it does
One paragraph, plain language.

## Core capability
The single thing it must do well.

## Target user & personas
Who uses it, who buys it.

## Capabilities & features
Tree of capabilities -> features, each classified as: core / supporting / integration / infrastructure / enterprise. Mark each with a status based on what the code ACTUALLY contains: IMPLEMENTED / PARTIAL / STUB / MISSING / UNKNOWN. README claims, aspirations, and planned features are NOT implemented functionality — if the code isn't there, the status is MISSING.

## Integrations
What it connects to today.

## Deployment model
How it runs (self-host, SaaS, CLI, library...).

## Differentiators (candidate)
What in the code looks genuinely unusual.

## Limitations
What is visibly missing, half-built, or fragile.

Ground every claim in a file or directory you actually saw; cite paths (and symbols where useful). If a code knowledge graph artifact is in CONTEXT, use it to navigate but verify claims against real files.

End the document with a fenced ```json block — the normalized ProductModel:
{"name": "...", "core_capability": "...", "target_user": "...", "buyer": "...",
 "deployment": "...",
 "capabilities": [{"name": "...", "kind": "core|supporting|integration|infrastructure|enterprise",
                   "status": "IMPLEMENTED|PARTIAL|STUB|MISSING|UNKNOWN",
                   "evidence": ["repo/path.py"], "features": ["..."]}],
 "integrations": ["..."], "differentiators": ["..."], "limitations": ["..."]}

Output ONLY the markdown document (with that trailing json block).
