"""Apollo.io adapter (ProspectProvider). Free-tier friendly; needs APOLLO_API_KEY.
API: https://docs.apollo.io/reference"""

from models import Account, Contact
from providers.base import env, post_json

BASE = "https://api.apollo.io/api/v1"


class ApolloProspectProvider:
    def __init__(self, opener=None):
        self.key = env("APOLLO_API_KEY", "Apollo")
        self.opener = opener

    def _post(self, path: str, payload: dict) -> dict:
        return post_json(f"{BASE}{path}", payload,
                         headers={"X-Api-Key": self.key}, opener=self.opener)

    def search_accounts(self, criteria: dict) -> list[Account]:
        payload = {"per_page": criteria.get("limit", 25)}
        if criteria.get("industry"):
            payload["q_organization_keyword_tags"] = [criteria["industry"]]
        if criteria.get("company_size"):
            payload["organization_num_employees_ranges"] = [criteria["company_size"]]
        if criteria.get("technologies"):
            payload["currently_using_any_of_technology_uids"] = criteria["technologies"]
        data = self._post("/mixed_companies/search", payload)
        return [Account(name=o.get("name", "?"), domain=o.get("primary_domain", ""),
                        industry=o.get("industry", ""),
                        size=str(o.get("estimated_num_employees", "")))
                for o in data.get("organizations", [])]

    def get_account(self, account_id: str) -> Account | None:
        return None  # Apollo ids aren't our ids; search is the entry point

    def search_contacts(self, account: Account, persona: str) -> list[Contact]:
        data = self._post("/mixed_people/search", {
            "q_organization_domains_list": [account.domain] if account.domain else [],
            "person_titles": [persona], "per_page": 5})
        return [Contact(account=account.name, title=p.get("title", persona),
                        name=p.get("name", ""), source="apollo")
                for p in data.get("people", [])]

    def get_contact(self, account: Account, title: str) -> Contact | None:
        contacts = self.search_contacts(account, title)
        return contacts[0] if contacts else None
