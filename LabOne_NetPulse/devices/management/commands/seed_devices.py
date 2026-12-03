from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


Type, Status = Device.Type, Device.Status
DEVICES = (
    ("CHE-R01", "Chennai Edge Router", Type.ROUTER, "10.10.1.1", Status.ONLINE, "Chennai"),
    ("CHE-S01", "Chennai Access Switch", Type.SWITCH, "10.10.1.2", Status.ONLINE, "Chennai"),
    ("CHE-H01", "Chennai DNS Server", Type.SERVER, "10.10.1.10", Status.OFFLINE, "Chennai"),
    ("BLR-R01", "Bengaluru Border Router", Type.ROUTER, "10.10.2.1", Status.ONLINE, "Bengaluru"),
    ("BLR-S01", "Bengaluru Core Switch", Type.SWITCH, "10.10.2.2", Status.OFFLINE, "Bengaluru"),
    ("BLR-H01", "Bengaluru Build Server", Type.SERVER, "10.10.2.10", Status.ONLINE, "Bengaluru"),
    ("HYD-R01", "Hyderabad WAN Router", Type.ROUTER, "10.10.3.1", Status.OFFLINE, "Hyderabad"),
    ("HYD-S01", "Hyderabad Access Switch", Type.SWITCH, "10.10.3.2", Status.ONLINE, "Hyderabad"),
    ("HYD-H01", "Hyderabad File Server", Type.SERVER, "10.10.3.10", Status.ONLINE, "Hyderabad"),
    ("CBE-R01", "Coimbatore Branch Router", Type.ROUTER, "10.10.4.1", Status.ONLINE, "Coimbatore"),
    ("CBE-S01", "Coimbatore Floor Switch", Type.SWITCH, "10.10.4.2", Status.ONLINE, "Coimbatore"),
    ("CBE-H01", "Coimbatore Backup Server", Type.SERVER, "10.10.4.10", Status.OFFLINE, "Coimbatore"),
    ("BOM-R01", "Mumbai Transit Router", Type.ROUTER, "10.10.5.1", Status.ONLINE, "Mumbai"),
    ("BOM-S01", "Mumbai Distribution Switch", Type.SWITCH, "10.10.5.2", Status.ONLINE, "Mumbai"),
    ("BOM-H01", "Mumbai Metrics Server", Type.SERVER, "10.10.5.10", Status.ONLINE, "Mumbai"),
)


class Command(BaseCommand):
    help = "Add the NetPulse training inventory without changing existing devices."

    def handle(self, *args, **options):
        created = 0
        with transaction.atomic():
            for device_id, name, kind, ip, status, location in DEVICES:
                _, inserted = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults={
                        "device_name": name, "device_type": kind, "ip_address": ip,
                        "status": status, "location": location,
                    },
                )
                created += int(inserted)
            total = Device.objects.count()
        self.stdout.write(f"Created: {created}; existing: {len(DEVICES) - created}; current total: {total}")
