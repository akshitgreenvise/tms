"""Seed database with dashboard mock data. Run: python -m app.seed"""
import asyncio

from sqlalchemy import select

from app.core.database import AsyncSessionLocal, init_db
from app.core.security import hash_password
from app.models.alert import Alert
from app.models.fault import FaultPrediction
from app.models.membership import Membership
from app.models.rbac import Permission, Role
from app.models.organization import Organization, OrganizationLicense
from app.models.recommended_action import RecommendedAction
from app.models.sensor import SensorReading
from app.models.substation import Substation
from app.models.transformer import Transformer
from app.models.user import User
from app.models.weather import WeatherReading

PERMISSIONS = [
    ("admin:all", "Full system access"),
    ("substations:read", "View substation info"),
    ("transformers:read", "View transformers"),
    ("sensors:read", "View sensor readings"),
    ("alerts:read", "View alerts"),
    ("alerts:write", "Acknowledge alerts"),
    ("actions:read", "View recommended actions"),
    ("faults:read", "View fault predictions"),
    ("weather:read", "View weather"),
    ("dashboard:read", "View dashboard summary"),
]

ROLE_PERMS = {
    "super_admin": ["admin:all"],
    "admin": ["admin:all"],
    "engineer": [
        "substations:read",
        "transformers:read",
        "sensors:read",
        "alerts:read",
        "alerts:write",
        "actions:read",
        "faults:read",
        "weather:read",
        "dashboard:read",
    ],
    "operator": [
        "substations:read",
        "transformers:read",
        "sensors:read",
        "alerts:read",
        "actions:read",
        "faults:read",
        "weather:read",
        "dashboard:read",
    ],
    "viewer": ["transformers:read", "sensors:read", "dashboard:read"],
}

ORG_ROLE_LEVELS = {
    "super_admin": 100,
    "admin": 80,
    "engineer": 60,
    "operator": 40,
    "viewer": 20,
}

TRANSFORMERS = [
    ("TX-01", "Transformer 01", 40, "220kV/66kV", 8, "good"),
    ("TX-02", "Transformer 02", 40, "220kV/66kV", 12, "warn"),
    ("TX-03", "Transformer 03", 25, "66kV/11kV", 5, "good"),
    ("TX-04", "Transformer 04", 25, "66kV/11kV", 15, "danger"),
    ("TX-05", "Transformer 05", 63, "220kV/33kV", 3, "good"),
    ("TX-06", "Transformer 06", 63, "220kV/33kV", 18, "critical"),
]

BASE_READINGS = [
    (88, 62, 78, 94, 55, 210, 215, 208, 65.8, 65.7, 65.9, 72, "good"),
    (71, 74, 95, 82, 68, 245, 240, 255, 64.9, 65.1, 64.7, 85, "warn"),
    (92, 55, 68, 97, 48, 165, 167, 163, 10.9, 11.0, 10.9, 58, "good"),
    (52, 88, 112, 71, 82, 195, 210, 185, 10.4, 10.7, 10.2, 91, "danger"),
    (96, 48, 61, 99, 44, 320, 318, 322, 33.1, 33.0, 33.1, 64, "good"),
    (34, 102, 128, 58, 95, 285, 270, 302, 31.8, 32.2, 31.5, 98, "critical"),
]

FAULT_NAMES = [
    "Winding Insulation Degradation",
    "Overheating Risk",
    "Oil Contamination",
    "Phase Imbalance",
    "Bushing Failure",
]
FAULT_BASE = [
    [3, 5, 8, 12, 2],
    [15, 22, 8, 5, 4],
    [2, 4, 3, 8, 1],
    [42, 35, 18, 22, 9],
    [1, 2, 1, 3, 1],
    [68, 55, 42, 38, 19],
]

ALERTS = [
    ("critical", "🔴", "TX-06: Critical Winding Overtemp", "Winding temp 128°C exceeds 120°C threshold. Immediate de-loading recommended.", "Initiate Emergency Cool-Down Protocol", "TX-06"),
    ("danger", "🟠", "TX-04: Oil Level Low — 71%", "Oil level dropped 12% in 48 hours. Possible seal failure. Inspect immediately.", "Schedule Inspection Today", "TX-04"),
    ("warn", "🟡", "TX-02: Phase Imbalance Detected", "Phase B current 6% higher than R. Monitor for progression above 8%.", "Check Load Distribution", "TX-02"),
    ("info", "🔵", "TX-01: Scheduled Maintenance Due", "Oil filtration due in 7 days based on DGA trend. Plan downtime window.", "Schedule Maintenance Window", "TX-01"),
    ("info", "🔵", "TX-06: RUL Estimate Updated", "Remaining useful life model revised to 14 months. Procurement recommended.", "Review Replacement Plan", "TX-06"),
]

ACTIONS = [
    (1, "danger", "Emergency: De-load TX-06", "Winding temp critical. Reduce load to <60% until cooled.", "⏱ Immediate", "TX-06"),
    (2, "warn", "Schedule TX-04 Oil Inspection", "Oil level trend indicates seal degradation. Physical check needed.", "📅 Within 24h", "TX-04"),
    (3, "", "Balance TX-02 Phase Load", "Redistribute loads to equalize RYB current within 5% tolerance.", "📅 This Week", "TX-02"),
]


async def seed() -> None:
    await init_db()
    async with AsyncSessionLocal() as db:
        import os

        force = os.environ.get("FORCE_SEED", "").lower() in ("1", "true", "yes")
        existing = await db.execute(select(User).limit(1))
        if existing.scalar_one_or_none() and not force:
            print("Database already seeded. Set FORCE_SEED=1 to reseed.")
            return
        if force:
            from app.core.database import Base, engine

            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)

        perm_map: dict[str, Permission] = {}
        for code, desc in PERMISSIONS:
            p = Permission(code=code, description=desc)
            db.add(p)
            perm_map[code] = p
        await db.flush()

        role_map: dict[str, Role] = {}
        for name, codes in ROLE_PERMS.items():
            role = Role(name=name, description=name.title())
            role.permissions = [perm_map[c] for c in codes]
            db.add(role)
            role_map[name] = role
        await db.flush()

        org = Organization(
            name="BRPL",
            slug="brpl",
            logo_url="/static/clients/brpl/logo.png",
        )
        db.add(org)
        await db.flush()
        db.add(
            OrganizationLicense(
                organization_id=org.id,
                plan_name="enterprise",
                seat_limit=50,
                status="active",
            )
        )

        super_admin = User(
            email="admin@transformeriq.local",
            full_name="System Admin",
            hashed_password=hash_password("admin123"),
            roles=[role_map["super_admin"]],
        )
        engineer = User(
            email="eng_vikas@example.com",
            full_name="Vikas Engineer",
            hashed_password=hash_password("changeme123"),
            roles=[role_map["engineer"]],
        )
        db.add_all([super_admin, engineer])
        await db.flush()
        db.add(
            Membership(
                organization_id=org.id,
                user_id=super_admin.id,
                role_name="super_admin",
                role_level=ORG_ROLE_LEVELS["super_admin"],
                is_owner=True,
            )
        )
        db.add(
            Membership(
                organization_id=org.id,
                user_id=engineer.id,
                role_name="engineer",
                role_level=ORG_ROLE_LEVELS["engineer"],
            )
        )

        substation = Substation(
            code="alpha",
            name="Substation Alpha",
            voltage="220kV/66kV",
            grid_zone="North-East Feeder",
            mqtt_prefix="substation/alpha",
        )
        db.add(substation)
        await db.flush()

        tx_by_unit: dict[str, Transformer] = {}
        for i, (unit_id, name, cap, volt, age, status) in enumerate(TRANSFORMERS):
            tx = Transformer(
                unit_id=unit_id,
                name=name,
                capacity_mva=cap,
                voltage=volt,
                age_years=age,
                status=status,
                substation_id=substation.id,
            )
            db.add(tx)
            await db.flush()
            tx_by_unit[unit_id] = tx

            b = BASE_READINGS[i]
            for _ in range(20):
                db.add(
                    SensorReading(
                        transformer_id=tx.id,
                        sensor_type="temperature",
                        health=b[0],
                        lug_temp=b[1],
                        winding_temp=b[2],
                        oil_level=b[3],
                        oil_temp=b[4],
                        phase_r_i=b[5],
                        phase_y_i=b[6],
                        phase_b_i=b[7],
                        phase_r_v=b[8],
                        phase_y_v=b[9],
                        phase_b_v=b[10],
                        load_pct=b[11],
                        status=b[12],
                    )
                )
            for j, fname in enumerate(FAULT_NAMES):
                db.add(
                    FaultPrediction(
                        transformer_id=tx.id,
                        fault_name=fname,
                        probability_pct=FAULT_BASE[i][j],
                        sort_order=j,
                    )
                )

        for level, icon, title, desc, action, unit in ALERTS:
            db.add(
                Alert(
                    transformer_id=tx_by_unit[unit].id,
                    level=level,
                    icon=icon,
                    title=title,
                    description=desc,
                    action_label=action,
                    status="open",
                )
            )

        for priority, severity, title, desc, due, unit in ACTIONS:
            db.add(
                RecommendedAction(
                    transformer_id=tx_by_unit[unit].id,
                    priority=priority,
                    severity=severity,
                    title=title,
                    description=desc,
                    due_label=due,
                )
            )

        db.add(
            WeatherReading(
                substation_id=substation.id,
                temp_c=34,
                humidity_pct=68,
                wind_kmh=12,
                pressure_hpa=1012,
                heat_index_c=41,
                icon="⛅",
            )
        )

        await db.commit()
        print("Seed complete.")
        print("  Engineer: eng_vikas@example.com / changeme123")
        print("  Super Admin: admin@transformeriq.local / admin123")


if __name__ == "__main__":
    asyncio.run(seed())
