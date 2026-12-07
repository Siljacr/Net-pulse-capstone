from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from examples.demo_alerts import DEMO_PREFIX, cleanup_demo_alerts, seed_demo_alerts


def test_demo_alert_seed_is_repeatable_and_cleanup_preserves_existing_data(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'demo-alerts.db'}")
    Base.metadata.create_all(bind=engine)
    device_id = uuid4()

    with Session(engine) as session:
        session.add(
            DeviceRow(
                device_id=device_id,
                name="Existing Router",
                device_type="router",
                ip_address="192.0.2.10",
                status="online",
            )
        )
        session.add(
            AlertRow(
                device_id=device_id,
                message="Existing learner alert",
                timestamp=datetime.now(timezone.utc),
            )
        )
        session.commit()

        assert seed_demo_alerts(session) == 3
        session.commit()
        assert seed_demo_alerts(session) == 0
        session.commit()
        assert session.scalar(select(func.count()).select_from(AlertRow)) == 4
        assert session.scalar(
            select(func.count())
            .select_from(AlertRow)
            .where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
        ) == 3

        assert cleanup_demo_alerts(session) == 3
        session.commit()
        assert session.scalar(select(func.count()).select_from(AlertRow)) == 1
        assert session.scalar(select(AlertRow.message)) == "Existing learner alert"
        assert session.get(DeviceRow, device_id).name == "Existing Router"

    engine.dispose()