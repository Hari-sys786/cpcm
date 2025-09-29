import asyncio
from langgraph.graph import StateGraph, END

# Import all agents
from src.agent_orch.agents.metric_collector import MetricCollectorAgent
from src.agent_orch.agents.forecasting import ForecastingAgent
from src.agent_orch.agents.rightsizing import RightsizingAgent
from src.agent_orch.agents.anomaly_detector import AnomalyDetectorAgent
from src.agent_orch.agents.cost_analyzer import CostAnalyzerAgent
from src.agent_orch.agents.scaler_trigger import ScalerTriggerAgent
from src.agent_orch.agents.dashboard_publisher import DashboardPublisherAgent
from src.agent_orch.agents.alerting import AlertingAgent
from src.agent_orch.agents.action_executor import ScalingAgent
from src.agent_orch.agents.notification import NotificationAgent


def build_graph():
    """Builds a LangGraph workflow that connects all agents in sequence."""
    graph = StateGraph(dict)

    # === Initialize agents ===
    collector = MetricCollectorAgent()
    forecaster = ForecastingAgent()
    rightsize_calculator = RightsizingAgent()
    anomaly = AnomalyDetectorAgent()
    cost_analyzer = CostAnalyzerAgent()
    scaler = ScalerTriggerAgent()
    dashboard = DashboardPublisherAgent()
    alerting = AlertingAgent()
    executor = ScalingAgent()
    notification = NotificationAgent()

    # === Node definitions (await each agent) ===
    async def step_collector(state): return await collector.run(state)
    async def step_forecaster(state): return await forecaster.run(state)
    async def step_rightsizer(state): return  await rightsizer.run(state)
    async def step_notification(state): return  notification.run(state)
    async def step_anomaly(state): return  anomaly.run(state)
    async def step_cost_analyzer(state): return  cost_analyzer.run(state)
    async def step_scaler(state): return  scaler.run(state)
    async def step_scaling(state):
        if state["recommendation"]["decision"] != "no_change" and state.get("manual_proceed", False):
            return scaler.run(state)
        return state

    async def step_dashboard(state): return  dashboard.run(state)
    async def step_alerting(state): return  alerting.run(state)
    async def step_executor(state): return  executor.run(state)

    # === Add nodes ===
    graph.add_node("collector", step_collector)
    graph.add_node("forecaster", step_forecaster)
    graph.add_node("rightsize_calculator", step_rightsizer)
    graph.add_node("Notification", step_notification)
    graph.add_node("anomaly", step_anomaly)
    graph.add_node("cost_analyzer", step_cost_analyzer)
    graph.add_node("scaler", step_scaler)
    graph.add_node("dashboard", step_dashboard)
    graph.add_node("alerting", step_alerting)
    graph.add_node("executor", step_executor)

    # === Define flow ===
    graph.set_entry_point("collector")
    graph.add_edge("collector", "forecaster")
    graph.add_edge("forecaster", "rightsize_calculator")
    graph.add_edge("rightsize_calculator", "Notification")
    graph.add_edge("Notification", "executor")
    #graph.add_edge("scaler", "cost_analyzer")
    ##graph.add_edge("cost_analyzer", "anomaly")
    #graph.add_edge("scaler", "dashboard")
    #graph.add_edge("dashboard", "alerting")
    #graph.add_edge("alerting", "executor")
    graph.add_edge("executor", END)

    return graph.compile()
