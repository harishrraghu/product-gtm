## Competitor Pricing Map

| Competitor | Pricing Model | Entry Price | Mid Tier | Enterprise |
| :--- | :--- | :--- | :--- | :--- |
| **Apollo.io** | Per-seat (Freemium) | Free / $49 / mo | $119 / user / mo | Custom |
| **Composio** | Usage (API calls) | Free (20k calls) | Pay-as-you-go | Custom |
| **Clay** | Usage (Credits/Actions) | $185 / mo | $495 / mo | Custom |
| **Artisan AI** | Seat + Usage | ~$2,000 / mo | ~$24k / yr | ~$80k+ / yr |
| **11x.ai** | Flat / Annual | ~$5,000 / mo | ~$50k–$60k / yr | Custom |

## Price vs Value Analysis

* **Apollo.io (Low Price / Broad Value):** Anchors the low end of the market with a freemium per-seat model, offering high value across all company sizes but leaning heavily on self-serve volume. It trades bespoke personalization for a massive, accessible contact database and basic orchestration.
* **Composio & Clay (Mid Price / Technical & RevOps Value):** Operate on usage-based models that scale with data consumption or API calls. They offer deep, customizable workflows and integrations, appealing to technical buyers (developers, RevOps) who want to build their own pipelines but want to maintain granular control over the data.
* **Artisan AI & 11x.ai (Premium Price / Enterprise Autonomous Value):** Anchor the premium enterprise market with hefty five-figure annual contracts. They sell fully autonomous "digital workers," abstracting away the orchestration entirely in exchange for massive time savings. They serve mature sales organizations that can afford high platform fees for end-to-end delegation.

## Recommended Pricing

**Recommendation:** Open-Core with a Paid "Pro" License

* **Free / OSS Tier:** The core CLI tool (pipeline orchestration, local signal extraction, human-in-the-loop gating, basic markdown/JSON generation, engineering task creation).
* **Pro Tier (Solo / Tech Founders):** ~$49 – $89 / month. Unlocks premium vendor integrations (HubSpot, Twenty, Apollo, Clay), advanced MCP server compatibility, and automated outbound syncing capabilities.
* **Team Tier (Startups):** ~$149 – $199 / month. Multi-user license for versioned ICP collaboration and centralized tracking across distributed local instances.

**Reasoning:**
* **Deployment Model:** `product-intel` is a local-first, zero-DB CLI tool. Developers and technical founders inherently expect local CLI tools (like linters, local servers, or git) to be open-source or free to install. Charging an upfront SaaS-like fee for a local tool creates massive friction. 
* **Target Buyer Budget:** Solo technical founders are highly budget-conscious. Pricing at $49-$89/mo undercuts Clay ($185/mo) while mirroring Apollo's entry tier, making it an easy credit card swipe for a founder trying to find product-market fit.
* **Competitor Anchors:** You cannot charge thousands of dollars a month like Artisan or 11x because your product requires the user to run it locally and supply their own API keys for LLMs and data enrichment.
* **Differentiation:** By making the "Engineering Task Creation" and local workflows free, you build a developer community. You monetize the GTM execution layer—gating the API integrations that actually connect the local insights to the outside world (CRMs, outbound pipelines).

## What to Test

1. **The "Bring Your Own Key" (BYOK) Discount Tolerance:** Validate if founders are willing to pay $49-$89/mo for the orchestrator *on top* of the API costs they will incur supplying their own Claude, Apollo, and HubSpot keys, or if this combined cost pushes them toward an all-in-one platform.
2. **Willingness to Pay for Local Integration:** Test whether technical founders view a local CLI integration layer as a premium paid feature, or if they expect it to be free because they feel they could build the API scripts themselves.
