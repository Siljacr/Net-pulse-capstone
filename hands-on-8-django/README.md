# NetPulse Django

An independent Django implementation of the NetPulse device-monitoring scenario. It uses its own SQLite database at `db.sqlite3`; it does not connect to the earlier FastAPI application's `netpulse.db`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8085
```

Windows PowerShell activation: `.venv\Scripts\Activate.ps1`.

Open the dashboard at `http://127.0.0.1:8085/` and Django Admin at `http://127.0.0.1:8085/admin/`. Create an administrator interactively with `python manage.py createsuperuser`; do not store credentials in source control.

For deployment, set `DJANGO_SECRET_KEY` in the environment. The checked-in fallback is only for local practice and must not be used in production.

## Project and App

The Django **project** (`netpulse_django`) holds configuration shared across the site, including settings and root URL routing. The **devices** app owns the `Device` model, admin configuration, views, templates and tests.

## Model, ORM and Migrations

`Device` stores a unique device ID, name, type, IP address, status, location and creation time. `python manage.py makemigrations` creates schema-change files; `python manage.py migrate` applies them to this project's `db.sqlite3`. Useful ORM examples:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.filter(device_type=Device.DeviceType.ROUTER)
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='edge')
```

Each queryset describes a database query; Django translates it to SQL and evaluates it against the configured database when results are needed.

## Repeatable Sample Data

Run the seed command twice to verify it is safe to repeat:

```bash
python manage.py seed_devices
python manage.py seed_devices
```

On a fresh database the first run creates 15 devices (5 Routers, 5 Switches, 5 Servers), with 11 Online, 4 Offline and 5 locations. The second run creates 0 records. The command uses `get_or_create(device_id=..., defaults=...)`; it never updates or deletes existing records. If learner records are already present, the dashboard displays the actual combined totals.

## Evidence Checklist

- Capture Django Admin showing Devices and the Add/Change actions after signing in with a locally created superuser.
- Capture the dashboard totals and inventory after seeding.
- Exercise name, ID, IP and location search, plus status and type filters.
- Confirm the Add Device link opens the Django Admin creation form.
- Keep the first and second seed command outputs and `python manage.py test` result.

## MTV Request Flow

Browser request -> URL pattern -> view -> model/ORM -> SQLite -> template -> browser response. Templates inherit the shared page layout and render values supplied by the view.

## Validation

```bash
python manage.py check
python manage.py test
```