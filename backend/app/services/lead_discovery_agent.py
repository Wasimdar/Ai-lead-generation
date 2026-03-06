from langgraph.graph import StateGraph, END
from app.services.ollama_service import query_ollama
from app.services.serper_service import search_company_info
from app.schemas import LeadSearchRequest, Company

class LeadDiscoveryState:
    def __init__(self, request: LeadSearchRequest):
        self.request = request
        self.companies = []

def search_companies(state: LeadDiscoveryState):
    query = f"companies in {state.request.industries} {state.request.geography or ''} {state.request.company_size or ''}"
    results = search_company_info(query)
    # Parse results to get company names
    companies = [result["title"] for result in results.get("organic", [])[:10]]
    state.companies = companies
    return state

def analyze_signals(state: LeadDiscoveryState):
    for company in state.companies:
        prompt = f"Analyze signals for {company} in {state.request.industries} indicating AI readiness."
        signals = query_ollama(prompt)
        # Process signals
        # For simplicity, assign priority
        priority = "High" if "AI" in signals else "Medium"
        # Add to state
    return state

# Define graph
graph = StateGraph(LeadDiscoveryState)
graph.add_node("search", search_companies)
graph.add_node("analyze", analyze_signals)
graph.add_edge("search", "analyze")
graph.add_edge("analyze", END)

lead_discovery_graph = graph.compile()

async def discover_leads(request: LeadSearchRequest) -> List[Company]:
    state = LeadDiscoveryState(request)
    result = await lead_discovery_graph.ainvoke(state)
    # Convert to Company objects
    companies = []
    for comp in result.companies:
        companies.append(Company(
            name=comp,
            industry=request.industries[0],
            size="Unknown",
            signals=["Sample signal"],
            priority="Medium",
            decision_makers=["CTO"],
            contacts=["email@example.com"],
            summary="Sample summary"
        ))
    return companies