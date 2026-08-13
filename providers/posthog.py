"""PostHog adapter (AnalyticsProvider). MIT core, self-host or free cloud.
Needs POSTHOG_API_KEY (project API key); POSTHOG_HOST optional."""

import os

from providers.base import env, post_json


class PostHogAnalyticsProvider:
    def __init__(self, opener=None):
        self.key = env("POSTHOG_API_KEY", "PostHog")
        self.host = os.environ.get("POSTHOG_HOST", "https://us.i.posthog.com").rstrip("/")
        self.opener = opener

    def capture(self, event: str, properties: dict) -> None:
        post_json(f"{self.host}/capture/", {
            "api_key": self.key, "event": event,
            "distinct_id": properties.get("distinct_id", "product-intel"),
            "properties": properties,
        }, opener=self.opener)
