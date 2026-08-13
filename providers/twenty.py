"""Twenty CRM adapter (CRMProvider). Self-hosted; needs TWENTY_BASE_URL +
TWENTY_API_KEY. REST API: {base}/rest/<objects>."""

from models import Account, Activity, Contact, Opportunity
from providers.base import env, post_json


class TwentyCRMProvider:
    def __init__(self, opener=None):
        self.base = env("TWENTY_BASE_URL", "Twenty").rstrip("/")
        self.headers = {"Authorization": f"Bearer {env('TWENTY_API_KEY', 'Twenty')}"}
        self.opener = opener

    def _post(self, path: str, payload: dict, method: str = "POST") -> dict:
        return post_json(f"{self.base}/rest/{path}", payload, self.headers,
                         method=method, opener=self.opener)

    def upsert_account(self, account: Account) -> None:
        self._post("companies", {"name": account.name,
                                 "domainName": {"primaryLinkUrl": account.domain},
                                 "employees": int(account.size) if account.size.isdigit() else None})

    def upsert_contact(self, contact: Contact) -> None:
        first, _, last = contact.name.partition(" ")
        self._post("people", {"name": {"firstName": first or contact.title, "lastName": last},
                              "jobTitle": contact.title})

    def get_account(self, name: str) -> dict | None:
        return None  # lookup needs the GraphQL API; upsert-only for now

    def create_deal(self, opp: Opportunity) -> None:
        self._post("opportunities", {"name": f"{opp.account}: {opp.pain or 'opportunity'}",
                                     "amount": {"amountMicros": int(opp.amount * 1_000_000),
                                                "currencyCode": opp.currency},
                                     "stage": opp.stage.upper()})

    update_deal = create_deal

    def get_deal(self, opportunity_id: str) -> dict | None:
        return None

    def create_activity(self, activity: Activity) -> None:
        self.create_note(activity.account, f"[{activity.type}] {activity.summary}")

    def create_note(self, account: str, note: str) -> None:
        self._post("notes", {"title": f"note re {account}", "bodyV2": {"markdown": note}})

    def create_task(self, account: str, task: str) -> None:
        self._post("tasks", {"title": task, "status": "TODO"})
