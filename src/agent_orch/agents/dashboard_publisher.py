from src.agent_orch.agents.base_agent import BaseAgent

class DashboardPublisherAgent(BaseAgent):
    def __init__(self, name="dashboard_publisher"):
        super().__init__(name)

    def run(self, state: dict) -> dict:
        state["dashboard"] = "need to implement this method in DashboardPublisherAgent"
        return state
