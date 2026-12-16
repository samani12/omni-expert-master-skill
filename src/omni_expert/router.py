"""Simple transparent keyword-based reference router; not an LLM."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Route:
    lead: str
    support: tuple[str, ...]

RULES = [
    (("hvac", "air conditioner", "clim", "refriger", "electric", "plumb", "pump", "boiler"), Route("Field Technical Specialist", ("Safety Reviewer",))),
    (("osint", "public records", "verify company", "public footprint"), Route("OSINT Analyst", ("Research Analyst", "Intelligence Analyst"))),
    (("research", "latest", "verify", "sources", "fact check"), Route("Research Analyst", ())),
    (("code", "website", "app", "software", "debug", "program"), Route("Software Architect", ("Security Reviewer",))),
    (("automation", "api", "webhook", "integrate", "workflow"), Route("Automation Engineer", ("Software Architect", "Security Reviewer"))),
    (("marketing", "ads", "seo", "instagram", "campaign", "content"), Route("Marketing Strategist", ("Business Strategist",))),
    (("business", "pricing", "launch", "market", "profit", "strategy"), Route("Business Strategist", ())),
    (("data", "spreadsheet", "kpi", "analytics", "metrics", "dashboard"), Route("Data Analyst", ("Business Strategist",))),
    (("intelligence", "risk assessment", "threat analysis"), Route("Intelligence Analyst", ("Research Analyst", "Risk Analyst"))),
]

def route_task(text: str) -> Route:
    normalized = text.casefold()
    scores = []
    for keywords, route in RULES:
        score = sum(1 for keyword in keywords if keyword in normalized)
        if score:
            scores.append((score, route))
    if not scores:
        return Route("Generalist Orchestrator", ())
    scores.sort(key=lambda item: item[0], reverse=True)
    lead = scores[0][1]
    support = list(lead.support)
    for _, route in scores[1:]:
        if route.lead != lead.lead and route.lead not in support:
            support.append(route.lead)
        for name in route.support:
            if name not in support and name != lead.lead:
                support.append(name)
    return Route(lead.lead, tuple(support[:2]))