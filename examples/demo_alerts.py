import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3

from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.db.database import DATABASE_URL, SessionLocal
from app.db.models import AlertRow, DeviceRow

DEMO_PREFIX = "[DEMO] Hands-on 7:"
DEMO_ALERTS = (
    ("Primary device timeout", 3),
    ("Primary device packet loss", 2),
    ("Primary device recovery check", 1),
    ("Secondary device latency", 0),
)


def seed_demo_alerts(session: Session) -> int:
    devices = session.scalars(select(DeviceRow).order_by(DeviceRow.name)).all()
    if not devices:
        raise ValueError("Create at least one device before seeding demo alerts.")

    existing_messages = set(
        session.scalars(
            select(AlertRow.message).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
        ).all()
    )
    timestamp = datetime.now(timezone.utc)
    created = 0
    alerts_to_seed = DEMO_ALERTS if len(devices) > 1 else DEMO_ALERTS[:3]

    for index, (description, minutes_ago) in enumerate(alerts_to_seed):
        message = f"{DEMO_PREFIX} {description}"
        if message in existing_messages:
            continue
        device = devices[min(index, len(devices) - 1)]
        session.add(
            AlertRow(
                device_id=device.device_id,
                message=message,
                timestamp=timestamp - timedelta(minutes=minutes_ago),
            )
        )
        created += 1

    session.flush()
    return created


def cleanup_demo_alerts(session: Session) -> int:
    result = session.execute(
        delete(AlertRow).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
    )
    return result.rowcount or 0


def backup_database(destination_dir: Path) -> Path:
    database_url = make_url(DATABASE_URL)
    if database_url.get_backend_name() != "sqlite" or not database_url.database:
        raise ValueError("The demo-alert utility requires the configured SQLite database.")

    source_path = Path(database_url.database).expanduser()
    if not source_path.is_absolute():
        source_path = Path.cwd() / source_path
    if not source_path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {source_path}")

    destination_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = destination_dir / f"netpulse-before-demo-alerts-{timestamp}.db"
    suffix = 1
    while backup_path.exists():
        backup_path = destination_dir / f"netpulse-before-demo-alerts-{timestamp}-{suffix}.db"
        suffix += 1

    source = sqlite3.connect(source_path)
    destination = sqlite3.connect(backup_path)
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    return backup_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove Hands-on 7 demo alerts.")
    parser.add_argument("action", choices=("seed", "cleanup"))
    action = parser.parse_args().action

    backup_path = backup_database(Path("submission-evidence"))
    with SessionLocal() as session:
        try:
            count = seed_demo_alerts(session) if action == "seed" else cleanup_demo_alerts(session)
            session.commit()
        except Exception:
            session.rollback()
            raise

    verb = "created" if action == "seed" else "removed"
    print(f"{verb} {count} demo alert(s); backup: {backup_path}")


if __name__ == "__main__":
    main()