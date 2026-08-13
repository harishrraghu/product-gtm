"""HubSpot adapter (CRMProvider). Free CRM tier works; needs HUBSPOT_TOKEN
(private app token). API: https://developers.hubspot.com/docs/api/crm"""

from models import Account, Activity, Contact, Opportunity
from providers.base import env, post_json

BASE = "https://api.hubapi.com/crm/v3/objects"


class HubSpotCRMProvider:
    def __init__(self, opener=None):
        self.headers = {"Authorization": f"Bearer {env('HUBSPOT_TOKEN', 'HubSpot')}"}
        self.opener = opener

    def _post(self, obj: str, properties: dict) -> dict:
        return post_json(f"{BASE}/{obj}", {"properties": properties},
                         self.headers, opener=self.opener)

    def upsert_account(self, account: Account) -> None:
        self._post("companies", {"name": account.name, "domain": account.domain,
                                 "industry": account.industry})

    def upsert_contact(self, contact: Contact) -> None:
        self._post("contacts", {"jobtitle": contact.title, "company": contact.account,
                                "email": contact.email, "firstname": contact.name})

    def get_account(self, name: str) -> dict | None:
        return post_json(f"{BASE}/companies/search",
                         {"filterGroups": [{"filters": [{"propertyName": "name",
                                                         "operator": "EQ", "value": name}]}]},
                         self.headers, opener=self.opener)

    def create_deal(self, opp: Opportunity) -> None:
        self._post("deals", {"dealname": f"{opp.account}: {opp.pain or 'opportunity'}",
                             "amount": str(opp.amount), "dealstage": "appointmentscheduled"})

    update_deal = create_deal

    def get_deal(self, opportunity_id: str) -> dict | None:
        return None

    def create_activity(self, activity: Activity) -> None:
        self._post("notes", {"hs_note_body": f"[{activity.type}] {activity.summary}"})

    def create_note(self, account: str, note: str) -> None:
        self._post("notes", {"hs_note_body": f"{account}: {note}"})

    def create_task(self, account: str, task: str) -> None:
        self._post("tasks", {"hs_task_subject": task, "hs_task_status": "NOT_STARTED"})
