from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = (
    ('RTR-001', 'Chennai Core Router', Device.DeviceType.ROUTER, '10.80.1.1', Device.Status.ONLINE, 'Chennai'),
    ('RTR-002', 'Bengaluru Edge Router', Device.DeviceType.ROUTER, '10.80.1.2', Device.Status.ONLINE, 'Bengaluru'),
    ('RTR-003', 'Hyderabad Distribution Router', Device.DeviceType.ROUTER, '10.80.1.3', Device.Status.ONLINE, 'Hyderabad'),
    ('RTR-004', 'Coimbatore Branch Router', Device.DeviceType.ROUTER, '10.80.1.4', Device.Status.ONLINE, 'Coimbatore'),
    ('RTR-005', 'Mumbai Gateway Router', Device.DeviceType.ROUTER, '10.80.1.5', Device.Status.ONLINE, 'Mumbai'),
    ('SWT-101', 'Chennai Access Switch', Device.DeviceType.SWITCH, '10.80.1.6', Device.Status.ONLINE, 'Chennai'),
    ('SWT-102', 'Bengaluru Core Switch', Device.DeviceType.SWITCH, '10.80.1.7', Device.Status.ONLINE, 'Bengaluru'),
    ('SWT-103', 'Hyderabad Access Switch', Device.DeviceType.SWITCH, '10.80.1.8', Device.Status.ONLINE, 'Hyderabad'),
    ('SWT-104', 'Coimbatore Floor Switch', Device.DeviceType.SWITCH, '10.80.1.9', Device.Status.ONLINE, 'Coimbatore'),
    ('SWT-105', 'Mumbai Distribution Switch', Device.DeviceType.SWITCH, '10.80.1.10', Device.Status.ONLINE, 'Mumbai'),
    ('SRV-201', 'Chennai Monitoring Server', Device.DeviceType.SERVER, '10.80.1.11', Device.Status.ONLINE, 'Chennai'),
    ('SRV-202', 'Bengaluru Archive Server', Device.DeviceType.SERVER, '10.80.1.12', Device.Status.OFFLINE, 'Bengaluru'),
    ('SRV-203', 'Hyderabad Application Server', Device.DeviceType.SERVER, '10.80.1.13', Device.Status.OFFLINE, 'Hyderabad'),
    ('SRV-204', 'Coimbatore Backup Server', Device.DeviceType.SERVER, '10.80.1.14', Device.Status.OFFLINE, 'Coimbatore'),
    ('SRV-205', 'Mumbai Reporting Server', Device.DeviceType.SERVER, '10.80.1.15', Device.Status.OFFLINE, 'Mumbai'),
)


class Command(BaseCommand):
    help = 'Create the Hands-on 8 sample devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        for device_id, device_name, device_type, ip_address, status, location in SEED_DEVICES:
            _device, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    'device_name': device_name,
                    'device_type': device_type,
                    'ip_address': ip_address,
                    'status': status,
                    'location': location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Created: {created_count}; existing: {existing_count}; '
                f'current total: {Device.objects.count()}'
            )
        )