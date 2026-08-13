"""Clay adapter (EnrichmentProvider). Clay's ingestion model is webhook-based:
you POST rows into a Clay table (CLAY_WEBHOOK_URL from the table's webhook
source), Clay runs its enrichment columns, results come back via Clay's own
export (HTTP API column -> your endpoint, or CSV). So enrich_* here is
fire-and-forget: it queues the entity in Clay and returns it unchanged."""

from models import Account, Contact, to_dict
from providers.base import env, post_json


class ClayEnrichmentProvider:
    def __init__(self, opener=None):
        self.url = env("CLAY_WEBHOOK_URL", "Clay")
        self.opener = opener

    def enrich_account(self, account: Account) -> Account:
        post_json(self.url, to_dict(account), opener=self.opener)
        return account  # async: results land via Clay's export, not this call

    def enrich_contact(self, contact: Contact) -> Contact:
        post_json(self.url, to_dict(contact), opener=self.opener)
        return contact
