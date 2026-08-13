"""Provider registry: capability -> named implementations, resolved from each
project's config.json `providers` section. Swap Apollo for the pipeline, or
HubSpot for the file CRM, by editing config — the intelligence code never changes.

config.json example:
  "providers": {"prospecting": "apollo", "crm": "twenty", "outreach": "draft"}
"""

from pathlib import Path

from providers.base import ProviderNotConfigured  # re-export for callers
from providers.local import (DraftOnlyOutreachProvider, FileCRMProvider,
                             GraphifyCodeIntelligence, LocalEnrichmentProvider,
                             MockEnrichmentProvider, MockMeetingProvider,
                             MockProspectProvider, MockSignalProvider,
                             PipelineProspectProvider, PipelineSignalProvider,
                             TranscriptFileMeetingProvider)
from providers.webhook import NullWorkflowProvider, WebhookWorkflowProvider

# name -> factory(pdir, config). Real adapters import lazily so a missing
# optional dependency or env var only bites when actually selected.
IMPLEMENTATIONS = {
    "prospecting": {
        "pipeline": lambda pdir, cfg: PipelineProspectProvider(pdir),
        "mock": lambda pdir, cfg: MockProspectProvider(),
        "apollo": lambda pdir, cfg: _apollo(),
    },
    "enrichment": {
        "local": lambda pdir, cfg: LocalEnrichmentProvider(),
        "mock": lambda pdir, cfg: MockEnrichmentProvider(),
        "clay": lambda pdir, cfg: _clay(),
    },
    "signals": {
        "pipeline": lambda pdir, cfg: PipelineSignalProvider(),
        "mock": lambda pdir, cfg: MockSignalProvider(),
    },
    "crm": {
        "file": lambda pdir, cfg: FileCRMProvider(pdir),
        "twenty": lambda pdir, cfg: _twenty(),
        "hubspot": lambda pdir, cfg: _hubspot(),
    },
    "outreach": {
        "draft": lambda pdir, cfg: DraftOnlyOutreachProvider(pdir),
        "smtp": lambda pdir, cfg: _smtp(pdir),
    },
    "meetings": {
        "transcript-file": lambda pdir, cfg: TranscriptFileMeetingProvider(),
        "mock": lambda pdir, cfg: MockMeetingProvider(),
        "vexa": lambda pdir, cfg: _vexa(),
    },
    "analytics": {
        "none": lambda pdir, cfg: None,
        "posthog": lambda pdir, cfg: _posthog(),
    },
    "workflow": {
        "none": lambda pdir, cfg: NullWorkflowProvider(),
        "webhook": lambda pdir, cfg: WebhookWorkflowProvider(cfg.get("webhook_url", "")),
    },
    "code_intelligence": {
        "graphify": lambda pdir, cfg: GraphifyCodeIntelligence(),
    },
}

DEFAULTS = {"prospecting": "pipeline", "enrichment": "local", "signals": "pipeline",
            "crm": "file", "outreach": "draft", "meetings": "transcript-file",
            "analytics": "none", "workflow": "none", "code_intelligence": "graphify"}


def _apollo():
    from providers.apollo import ApolloProspectProvider
    return ApolloProspectProvider()

def _clay():
    from providers.clay import ClayEnrichmentProvider
    return ClayEnrichmentProvider()

def _twenty():
    from providers.twenty import TwentyCRMProvider
    return TwentyCRMProvider()

def _hubspot():
    from providers.hubspot import HubSpotCRMProvider
    return HubSpotCRMProvider()

def _smtp(pdir):
    from providers.smtp_outreach import SmtpOutreachProvider
    return SmtpOutreachProvider(pdir)

def _vexa():
    from providers.vexa import VexaMeetingProvider
    return VexaMeetingProvider()

def _posthog():
    from providers.posthog import PostHogAnalyticsProvider
    return PostHogAnalyticsProvider()


def selection(config: dict) -> dict:
    """capability -> chosen implementation name."""
    return {**DEFAULTS, **config.get("providers", {})}


def registry(pdir: Path, config: dict | None = None) -> dict:
    """capability -> provider instance for one project."""
    config = config or {}
    instances = {}
    for capability, name in selection(config).items():
        impls = IMPLEMENTATIONS[capability]
        if name not in impls:
            raise ProviderNotConfigured(
                f"unknown {capability} provider '{name}' — options: {sorted(impls)}")
        instances[capability] = impls[name](pdir, config)
    return instances
