import json
import requests
from src.agent_orch.agents.base_agent import BaseAgent
from src.agent_orch.utils.notifier import send_notification  # Slack/Email

class AlertingAgent(BaseAgent):
    def __init__(self, manual_confirm_api: str = None):
        """
        manual_confirm_api: optional API endpoint that returns "yes" to proceed
        """
        super().__init__(name="AnomalyNotificationAgent")
        self.manual_confirm_api = manual_confirm_api

    def run(self, state: dict) -> dict:
        # Validate required input
        self.validate_input(state, required_keys=["anomalies", "server_id", "resource_type"])

        anomalies = state.get("anomalies", [])
        server_id = state["server_id"]
        resource_type = state["resource_type"]

        # Build notification content
        message = {
            "server_id": server_id,
            "resource_type": resource_type,
            "anomaly_count": len(anomalies),
            "anomalies": anomalies
        }

        # Log and send notification
        self.logger.info(f"Anomaly Notification message: {json.dumps(message, indent=2)}")
        try:
            send_notification(
                title=f"[Anomaly Alert] {server_id} - {resource_type}",
                message=json.dumps(message, indent=2),
                level="warning"
            )
            state["notification_status"] = "sent"
        except Exception as e:
            self.logger.error(f"Notification sending failed: {e}")
            state["notification_status"] = f"failed: {str(e)}"

        # --- Manual approval via API ---
        proceed = True
        if self.manual_confirm_api:
            try:
                resp = requests.get(self.manual_confirm_api, timeout=30)
                proceed = resp.text.strip().lower() == "yes"
                state["manual_confirm_status"] = resp.text.strip()
            except Exception as e:
                proceed = False
                state["manual_confirm_status"] = f"error: {str(e)}"

        state["manual_proceed"] = proceed

        # Attach notification result to state
        self.attach_result(state, key="notification", value=message)
        return state
