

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