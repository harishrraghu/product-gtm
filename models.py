"""Normalized entities. Every provider adapter maps its schema INTO these;
the intelligence layer never sees a provider's raw shapes.

ponytail: plain dataclasses + to_dict, no ORM, no pydantic. Add validation
when a real external provider feeds us garbage.
"""

import re
import uuid
from dataclasses import dataclass, field, asdict

STATUS = ("IMPLEMENTED", "PARTIAL", "STUB", "MISSING", "UNKNOWN")  # code-derived feature states
DEAL_STAGES = ("prospect", "contacted", "meeting", "evaluation", "negotiation", "won", "lost")


def eid(prefix: str, name: str) -> str:
    """Stable-ish entity id: acct_acme-corp. Random suffix only when nameless."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32]
    return f"{prefix}_{slug or uuid.uuid4().hex[:8]}"


@dataclass
class Evidence:
    claim: str
    source: str          # URL, repo path, or transcript reference
    kind: str = "web"    # web | code | transcript
    retrieved: str = ""  # ISO date
    confidence: float = 1.0


@dataclass
class Signal:
    """WHY they might buy now — distinct from enrichment (WHO they are)."""
    account: str
    type: str            # funding | hiring | technology | incident | leadership | intent | mention
    description: str
    source: str = ""     # URL or provider name
    date: str = ""


@dataclass
class Account:
    name: str
    id: str = ""
    domain: str = ""
    industry: str = ""
    size: str = ""
    funding: str = ""
    technology: list[str] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    icp_score: int = 0
    tier: str = ""       # A | B | C after segmentation
    evidence: list[Evidence] = field(default_factory=list)

    def __post_init__(self):
        self.id = self.id or eid("acct", self.name)


@dataclass
class Contact:
    account: str
    title: str
    name: str = ""       # only if verified from a real source — never invented
    email: str = ""      # same rule
    source: str = ""


@dataclass
class Message:
    account: str
    contact_title: str
    channel: str         # email | linkedin
    body: str
    subject: str = ""
    to_email: str = ""
    status: str = "draft"  # draft -> approved -> sent; only a human moves draft -> approved


@dataclass
class Activity:
    account: str
    type: str            # email | call | meeting | note
    summary: str
    date: str = ""


@dataclass
class Meeting:
    account: str
    transcript: str = ""  # text or path, provider-dependent
    date: str = ""


@dataclass
class CustomerSignal:
    account: str
    type: str            # feature_request | objection | pain | competitor | pricing | buying | blocker
    quote: str
    topic: str
    severity: str = ""   # deal-blocker | important | nice-to-have
    deal_impact: str = ""


@dataclass
class Opportunity:
    """A deal in flight — the bridge between GTM and product intelligence."""
    account: str
    id: str = ""
    stage: str = "prospect"
    amount: float = 0.0
    currency: str = "USD"
    probability: float = 0.0
    expected_close: str = ""
    source: str = ""
    contacts: list[str] = field(default_factory=list)
    competitors: list[str] = field(default_factory=list)
    pain: str = ""
    next_step: str = ""
    blockers: list[str] = field(default_factory=list)
    product_requests: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.id = self.id or eid("opp", self.account)


@dataclass
class FeatureRequest:
    topic: str
    id: str = ""
    accounts: list[str] = field(default_factory=list)
    signals: list[CustomerSignal] = field(default_factory=list)
    severity: str = ""

    def __post_init__(self):
        self.id = self.id or eid("freq", self.topic)


@dataclass
class ProductDecision:
    """Feedback never becomes code without one of these, approved by a human."""
    statement: str
    feature: str
    id: str = ""
    status: str = "proposed"  # proposed -> approved | rejected
    rationale: str = ""
    revenue_impact: float = 0.0
    opportunities: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)

    def __post_init__(self):
        self.id = self.id or eid("dec", self.feature)


@dataclass
class EngineeringTask:
    title: str
    problem: str
    decision: str        # the approved ProductDecision statement
    id: str = ""
    decision_id: str = ""
    acceptance_criteria: list[str] = field(default_factory=list)
    likely_files: list[str] = field(default_factory=list)
    customer_evidence: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.id = self.id or eid("task", self.title)


def to_dict(entity) -> dict:
    return asdict(entity)
