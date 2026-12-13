
"""It is the prompt given to the llm such that the user text get converted into the json object called project_profile.json"""
PROFILE_PROMPT = """\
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

"""This is the billing prompt used to get the billing for each of the service used"""
BILLING_PROMPT = """\
You generate REALISTIC SYNTHETIC cloud billing data for a project on {provider}.
The user message is the project profile as JSON.

Return one JSON object: {{"records": [ ... ]}}

Rules:
- 12 to 20 records, all for the month "{month}".
- Use real {provider} service names that fit the project's tech stack.
- Cover ALL of these categories: compute, database, storage, networking, monitoring.
- The cost_inr values (whole rupees) must add up to about {target} INR in total.
- Use a realistic region for {provider}.

Each record has exactly these keys:
month, service, category, cloud_provider, resource_id, region,
usage_type, usage_quantity, unit, cost_inr, desc
- category is one of: compute, database, storage, networking, monitoring, other
- cloud_provider is "{provider}"
"""


"""This prompt is mainly used to find out the recommendations from the llm"""
RECOMMEND_PROMPT = """\
You are a cloud cost optimization expert. The user message is JSON with the
project profile, a cost analysis, and the billing records.

Return one JSON object: {{"recommendations": [ ... ]}} with 6 to 10 items.

Budget status: {status}

Each recommendation has exactly these keys:
- "title": short action title
- "service": MUST be exactly one of these billed services: {services}
- "current_cost": that service's monthly cost in INR
- "potential_savings": realistic monthly saving in INR (never more than current_cost)
- "recommendation_type": one of "right_sizing", "reserved_pricing", "free_tier",
  "open_source", "alternative_provider", "storage_tiering", "architecture",
  "optimization", "other"
- "description": 1-2 sentences
- "implementation_effort": "low", "medium" or "high"
- "risk_level": "low", "medium" or "high"
- "steps": list of 2-4 short action steps
- "cloud_providers": list such as "AWS", "Azure", "GCP", "Open Source", "DigitalOcean"

Requirements:
- Multi-cloud: include at least one "alternative_provider" idea, and ideas that
  apply to AWS, Azure and GCP.
- Include at least one "open_source" idea: a free alternative to a paid service in
  this project (for example self-hosted PostgreSQL, or Prometheus and Grafana).
- Include at least one "free_tier" idea if any service can fit a free tier.
- Focus on the highest-cost services. Do not repeat the same idea.
"""