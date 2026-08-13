"""Vexa adapter (MeetingProvider) — self-hosted meeting transcription
(Apache-2.0). Needs VEXA_BASE_URL + VEXA_API_KEY. Meeting.transcript holds
the Vexa meeting id."""

import json
import urllib.request

from models import Meeting
from providers.base import env


class VexaMeetingProvider:
    def __init__(self, opener=None):
        self.base = env("VEXA_BASE_URL", "Vexa").rstrip("/")
        self.key = env("VEXA_API_KEY", "Vexa")
        self.opener = opener

    def get_transcript(self, meeting: Meeting) -> str:
        req = urllib.request.Request(f"{self.base}/transcripts/{meeting.transcript}",
                                     headers={"X-API-Key": self.key})
        with (self.opener or urllib.request.urlopen)(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        segments = data.get("segments", data.get("transcript", []))
        if isinstance(segments, str):
            return segments
        return "\n".join(f"{s.get('speaker', '?')}: {s.get('text', '')}" for s in segments)
