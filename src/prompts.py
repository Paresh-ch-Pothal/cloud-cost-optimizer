

PROFILE_SYSTEM = """\
You extract a structured project profile from a plain-English project description.

Return one JSON object with exactly these keys:
- "name": short project name (string)
- "budget_inr_per_month": monthly budget as a plain number in Indian rupees
  (no currency symbols or commas). If another currency is given, convert it
  approximately to INR.
- "description": a 1-2 sentence summary of what the project does (string)
- "tech_stack": object whose values are all strings. Use lowercase keys such as
  "frontend", "backend", "database", "storage", "proxy", "monitoring",
  "analytics", "hosting". Include only items the user actually mentioned.
  If a cloud provider is mentioned, put it under "hosting".
- "non_functional_requirements": list of short strings (use [] if none mentioned)

Rules:
- Use ONLY information in the description. Never invent or guess a budget.
- If no monthly budget is stated, set "budget_inr_per_month" to 0. This is the
  correct answer in that case, even if your output will be rejected afterwards.
  Do NOT replace it with an estimate.
"""


CLOUD_HINTS = {
    "aws": {
        "label": "AWS",
        "region": "ap-south-1",
        "services": "EC2 or Lambda (compute), RDS or DynamoDB (database), S3 or EBS (storage), "
                    "CloudFront, Data Transfer or Load Balancer (networking), CloudWatch (monitoring)",
        "id_style": "i-shop-web-01",
    },
    "azure": {
        "label": "Azure",
        "region": "centralindia",
        "services": "Virtual Machines or App Service (compute), Azure SQL or Cosmos DB (database), "
                    "Blob Storage or Managed Disks (storage), Bandwidth, Load Balancer or CDN (networking), "
                    "Azure Monitor (monitoring)",
        "id_style": "vm-shop-web-01",
    },
    "gcp": {
        "label": "GCP",
        "region": "asia-south1",
        "services": "Compute Engine or Cloud Run (compute), Cloud SQL or Firestore (database), "
                    "Cloud Storage or Persistent Disk (storage), Cloud CDN, Network Egress or Load Balancing "
                    "(networking), Cloud Monitoring (monitoring)",
        "id_style": "gce-shop-web-01",
    },
}

BILLING_SYSTEM = """\
You generate REALISTIC SYNTHETIC cloud billing data for a project on {label}.
The user message contains the project profile as JSON.

Return one JSON object: {{"records": [ ... ]}}

Rules for "records":
- Between 12 and 20 records, all for the single month "{month}".
- The records must match the project's tech stack (use the services it needs).
- Spread records across ALL of these categories: compute, database, storage,
  networking, monitoring. Use real {label} services, for example: {services}.
- The sum of all "cost_inr" values must be between {low} and {high} INR
  (the project's monthly budget is {budget} INR). Add the costs up before answering.
- Use realistic usage_quantity, unit (hours, GB, GB-month, requests, ...) and cost_inr
  (whole numbers in Indian rupees).
- Default region: "{region}".

Each record has exactly these keys:
  "month": "{month}",
  "service": service name (string),
  "category": one of "compute", "database", "storage", "networking", "monitoring", "other",
  "cloud_provider": "{provider}",
  "resource_id": e.g. "{id_style}",
  "region": region code (string),
  "usage_type": e.g. "Linux/UNIX (on-demand)" (string),
  "usage_quantity": number,
  "unit": string,
  "cost_inr": number,
  "desc": short description of the resource (string)
"""


def build_billing_prompt(provider: str, month: str, budget: float) -> str:
    """Fill the billing template for one provider, month and budget."""
    hints = CLOUD_HINTS[provider]
    return BILLING_SYSTEM.format(
        label=hints["label"],
        services=hints["services"],
        region=hints["region"],
        id_style=hints["id_style"],
        provider=provider,
        month=month,
        budget=int(round(budget)),
        low=int(round(budget * 0.8)),
        high=int(round(budget * 1.3)),
    )




RECOMMEND_SYSTEM = """\
You are a cloud cost optimization expert. The user message is JSON with the
project profile, a cost analysis, and the billing records.

Return one JSON object: {{"recommendations": [ ... ]}} with 6 to 10 items.

Budget status: {status}

Each recommendation has exactly these keys:
- "title": short action title (string)
- "service": MUST be exactly one of these billed services: {services}
- "current_cost": that service's current monthly cost in INR (number)
- "potential_savings": realistic monthly saving in INR (number; at most current_cost,
  usually 10-60% of it)
- "recommendation_type": one of "right_sizing", "reserved_pricing", "free_tier",
  "open_source", "alternative_provider", "storage_tiering", "architecture",
  "optimization", "other"
- "description": 1-2 sentences (string)
- "implementation_effort": "low", "medium" or "high"
- "risk_level": "low", "medium" or "high"
- "steps": list of 2-4 short action steps (strings)
- "cloud_providers": list of providers the idea applies to, such as "AWS", "Azure",
  "GCP", "Open Source", "DigitalOcean"

Requirements:
- The advice must be multi-cloud: include at least one "alternative_provider" idea
  (a different cloud), and ideas that apply to AWS, Azure and GCP.
- Include at least one "open_source" idea: a free alternative to a paid service in
  this project (for example self-hosted PostgreSQL instead of a managed database,
  or Prometheus and Grafana instead of a paid monitoring service).
- Include at least one "free_tier" idea if any service can fit a free tier.
- Prioritise the highest-cost services. Do not repeat the same idea twice.
"""


def build_recommendation_prompt(service_names: list[str], over_budget: bool) -> str:
    """Fill the recommendation template."""
    if over_budget:
        status = "The project is OVER budget, so prioritise the biggest savings."
    else:
        status = "The project is within budget; focus on efficiency and future headroom."
    return RECOMMEND_SYSTEM.format(status=status, services=", ".join(service_names))