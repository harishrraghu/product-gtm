"""Webhook workflow adapter (WorkflowProvider): POSTs internal events to any
workflow engine's trigger URL (Activepieces / Windmill / n8n webhook node).
This is how 'event-driven workflows' work without embedding an engine."""

from providers.base import post_json


class WebhookWorkflowProvider:
    def __init__(self, url: str, opener=None):
        if not url:
            raise ValueError("webhook workflow provider needs a url (config 'webhook_url')")
        self.url = url
        self.opener = opener

    def emit(self, event: dict) -> None:
        post_json(self.url, event, opener=self.opener)


class NullWorkflowProvider:
    """Default: events stay in events.jsonl only."""

    def emit(self, event: dict) -> None:
        pass
