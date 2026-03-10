from langgraph.graph import StateGraph, END
from typing import Dict, Any

from .base_agent import AgentState
from .lead_discovery_agent import LeadDiscoveryAgent
from .lead_qualification_agent import LeadQualificationAgent
from .contact_identification_agent import ContactIdentificationAgent
from .outreach_agent import OutreachAgent


class AIAgents:
    def __init__(self):
        self._discovery = LeadDiscoveryAgent()
        self._qualification = LeadQualificationAgent()
        self._contact = ContactIdentificationAgent()
        self._outreach = OutreachAgent()
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        workflow = StateGraph(AgentState)

        # Register nodes — each node is the `.run()` method of its agent class
        workflow.add_node("lead_discovery_agent", self._discovery.run)
        workflow.add_node("lead_qualification_agent", self._qualification.run)
        workflow.add_node("contact_identification_agent", self._contact.run)
        workflow.add_node("outreach_agent", self._outreach.run)

        # Linear pipeline
        workflow.add_edge("lead_discovery_agent", "lead_qualification_agent")
        workflow.add_edge("lead_qualification_agent", "contact_identification_agent")
        workflow.add_edge("contact_identification_agent", "outreach_agent")
        workflow.add_edge("outreach_agent", END)

        workflow.set_entry_point("lead_discovery_agent")
        return workflow.compile()

    def run_workflow(self, initial_state: AgentState) -> Dict[str, Any]:
        result = self.graph.invoke(initial_state)
        return result["results"]


# Singleton — import this everywhere
ai_agents = AIAgents()