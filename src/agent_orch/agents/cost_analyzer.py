from src.agent_orch.agents.base_agent import BaseAgent

class CostAnalyzerAgent(BaseAgent):
    def __init__(self, name="cost_analyzer"):
        super().__init__(name)

    def run(self, state: dict) -> dict:
        state["cost_impact"] = "need to implement this method in CostAnalyzerAgent"
        return state
