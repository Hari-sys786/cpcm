from src.agent_orch.agents.base_agent import BaseAgent
from src.agent_orch.utils import DBConnect

class RightsizingAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="RightsizingAgent")
        self.db = DBConnect.DBConnect()

    async def run(self, state: dict) -> dict:
        # Ensure required inputs are present
        #self.validate_input(state, required_keys=["server_id", "resource_type", "forecast_run_id"])

        server_id = state["server_id"]
        resource_name = state["resource_type"]
        forecast_run_id = state["run_id"]

        query = f"""
        SELECT 
            vp.vpu_id,
            ROUND(AVG(vu.avg_usage), 2) AS avg_usage,
            fr_stats.forecasted_max,
            CASE
                WHEN fr_stats.forecasted_max < 35 AND MAX(vu.max_usage) < 30 AND AVG(vu.avg_usage) < 20 THEN 'scale_down'
                WHEN fr_stats.forecasted_max < 40 AND MAX(vu.max_usage) < 45 AND AVG(vu.avg_usage) < 30 THEN 'scale_down'
                WHEN fr_stats.forecasted_max < 55 AND MAX(vu.max_usage) < 60 AND AVG(vu.avg_usage) < 40 THEN 'scale_down'
                WHEN fr_stats.forecasted_max > 95 AND AVG(vu.avg_usage) > 80 THEN 'scale_up'
                WHEN fr_stats.forecasted_max > 90 AND AVG(vu.avg_usage) > 75 THEN 'scale_up'
                WHEN fr_stats.forecasted_max > 90 AND AVG(vu.avg_usage) > 70 THEN 'scale_up'
                WHEN fr_stats.forecasted_max > 85 AND AVG(vu.avg_usage) > 70 THEN 'scale_up'
                ELSE 'no_change'
            END AS decision,
            CASE
                WHEN fr_stats.forecasted_max < 35 AND MAX(vu.max_usage) < 30 AND AVG(vu.avg_usage) < 20 THEN 50
                WHEN fr_stats.forecasted_max < 40 AND MAX(vu.max_usage) < 45 AND AVG(vu.avg_usage) < 30 THEN 50
                WHEN fr_stats.forecasted_max < 55 AND MAX(vu.max_usage) < 60 AND AVG(vu.avg_usage) < 40 THEN 25
                WHEN fr_stats.forecasted_max > 95 AND AVG(vu.avg_usage) > 80 THEN 50
                WHEN fr_stats.forecasted_max > 90 AND AVG(vu.avg_usage) > 75 THEN 25
                WHEN fr_stats.forecasted_max > 90 AND AVG(vu.avg_usage) > 70 THEN 25
                WHEN fr_stats.forecasted_max > 85 AND AVG(vu.avg_usage) > 70 THEN 25
                ELSE 0
            END AS scale_percent
        FROM vm_usage_details vu
        INNER JOIN vm_primary_uri vp 
            ON vp.vpu_id = vu.vpu_id
        INNER JOIN vm_details v 
            ON v.vm_id = vp.vm_id
        INNER JOIN (
            SELECT 
                fru.vpu_id,
                MAX(fr.p_avg_usage) AS forecasted_max
            FROM forecast_results fr
            INNER JOIN forecast_runs fru 
                ON fru.run_id = fr.run_id
            WHERE fr.run_id = '{forecast_run_id}'
            GROUP BY fru.vpu_id
        ) fr_stats
            ON fr_stats.vpu_id = vp.vpu_id
        WHERE v.vm_id = '{server_id}'
          AND vp.resource_name = '{resource_name}'
        GROUP BY vp.vpu_id, fr_stats.forecasted_max
        ORDER BY decision DESC;
        """

        try:
            results = self.db.query(raw_query=query)
            if results:
                # Assuming single row for now
                row = results[0]
                recommendation = {
                    "vpu_id": row.get("vpu_id"),
                    "avg_usage": row.get("avg_usage"),
                    "forecasted_max": row.get("forecasted_max"),
                    "decision": row.get("decision"),
                    "scale_percent": row.get("scale_percent")
                }
                self.attach_result(state, key="recommendation", value=recommendation)
                print(recommendation)
            else:
                self.attach_result(state, key="recommendation", value={"decision": "no_data"})
        except Exception as e:
            self.attach_result(state, key="recommendation", value={"error": str(e)})

        return state
