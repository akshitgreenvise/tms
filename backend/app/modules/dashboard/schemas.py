from pydantic import BaseModel


class DashboardSummary(BaseModel):
    fleet_health_avg: int
    active_alerts: int
    critical_alerts: int
    warning_alerts: int
    total_load_mva: float
    max_fault_pct: float
    transformer_count: int
