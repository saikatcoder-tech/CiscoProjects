from collections import Counter
from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.device = Device.objects.create(
            device_id="R-01", device_name="Lab router", device_type=Device.Type.ROUTER,
            ip_address="192.0.2.1", location="Lab",
        )

    def test_creation_defaults(self):
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, "Online")
        self.assertIsNotNone(self.device.created_at)

    def test_duplicate_device_id_is_rejected(self):
        self.device.pk = None
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.device.save(force_insert=True)

    def test_readable_name(self):
        self.assertEqual(str(self.device), "R-01 - Lab router")


class DeviceAdminTests(SimpleTestCase):
    def test_device_registered_with_custom_admin(self):
        self.assertIsInstance(admin.site.get_model_admin(Device), DeviceAdmin)


class FrontendTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for device_id, name, kind, ip, status, location in [
            ("R-01", "Edge", "Router", "192.0.2.1", "Online", "North"),
            ("R-02", "Backup", "Router", "192.0.2.2", "Offline", "North"),
            ("S-01", "Core", "Switch", "192.0.2.3", "Offline", "South"),
        ]:
            Device.objects.create(device_id=device_id, device_name=name, device_type=kind,
                                  ip_address=ip, status=status, location=location)

    def test_dashboard_counts(self):
        response = self.client.get(reverse("devices:dashboard"))
        for label, count in [("Total devices", 3), ("Online", 1), ("Offline", 2),
                             ("Distinct locations", 2)]:
            self.assertContains(response, f"<dt>{label}</dt><dd>{count}</dd>", html=True)

    def test_inventory_row_and_admin_link(self):
        response = self.client.get(reverse("devices:list"))
        date = Device.objects.get(device_id="R-01").created_at.date().isoformat()
        for text in ("R-01", "Edge", "Router", "192.0.2.1", "Online", "North", date):
            self.assertContains(response, f">{text}<")
        self.assertContains(response, f'href="{reverse("admin:devices_device_add")}"')

    def test_search_fields(self):
        for query, matches in [("dg", ["R-01"]), ("r-02", ["R-02"]),
                               ("0.2.3", ["S-01"]), ("NORTH", ["R-01", "R-02"])]:
            with self.subTest(query=query):
                response = self.client.get(reverse("devices:list"), {"q": query})
                self.assertEqual([d.device_id for d in response.context["devices"]], matches)

    def test_combined_filters_and_retained_values(self):
        url = reverse("devices:list")
        params = {"q": "192.0.2", "device_type": "Router", "status": "Offline"}
        response = self.client.get(url, params)
        self.assertContains(response, "R-02")
        self.assertNotContains(response, "R-01")
        self.assertNotContains(response, "S-01")
        for value in ("Router", "Offline"):
            self.assertContains(response, f'value="{value}" selected')
        self.assertContains(response, 'value="192.0.2"')
        self.assertContains(response, f'href="{url}">Clear filters')

    def test_empty_states_and_escaped_search(self):
        url = reverse("devices:list")
        response = self.client.get(url, {"q": '"><test>'})
        self.assertContains(response, "No devices match your filters.")
        self.assertContains(response, 'value="&quot;&gt;&lt;test&gt;"')
        Device.objects.all().delete()  # Test database only.
        self.assertContains(self.client.get(url), "No devices registered yet.")


class SeedDevicesTests(TestCase):
    def seed(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        return output.getvalue().strip()

    def test_seed_counts_and_repeat(self):
        self.assertEqual(self.seed(), "Created: 15; existing: 0; current total: 15")
        self.assertEqual(self.seed(), "Created: 0; existing: 15; current total: 15")
        counts = self.client.get(reverse("devices:dashboard")).context["counts"]
        self.assertEqual(counts, {"total": 15, "online": 11, "offline": 4, "locations": 5})
        self.assertEqual(Counter(Device.objects.values_list("device_type", flat=True)),
                         {"Router": 5, "Switch": 5, "Server": 5})
        self.assertSetEqual(set(Device.objects.values_list("location", flat=True)),
                            {"Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai"})

    def test_collision_and_unrelated_learner_record_are_untouched(self):
        for device_id in ("CHE-R01", "LEARNER-1"):
            Device.objects.create(device_id=device_id, device_name="Custom", device_type="Server",
                                  ip_address="10.99.0.1", status="Offline", location="Lab")
        learner_rows = Device.objects.filter(location="Lab").order_by("pk")
        before = list(learner_rows.values())
        self.assertEqual(self.seed(), "Created: 14; existing: 1; current total: 16")
        self.assertEqual(list(learner_rows.values()), before)

    def test_inventory_and_admin_filters_and_add_form(self):
        self.seed()
        response = self.client.get(reverse("devices:list"), {
            "q": "dns", "status": "Offline", "device_type": "Server",
        })
        self.assertEqual([d.device_id for d in response.context["devices"]], ["CHE-H01"])
        add_url = reverse("admin:devices_device_add")
        self.assertContains(response, f'href="{add_url}"')
        user = get_user_model().objects.create_superuser(username="test-admin")
        self.client.force_login(user)
        self.assertContains(self.client.get(add_url), 'name="device_id"')
        for query in ("CHE-H01", "DNS", "10.10.1.10"):
            with self.subTest(query=query):
                result = self.client.get(reverse("admin:devices_device_changelist"), {
                    "q": query, "status__exact": "Offline", "device_type__exact": "Server",
                })
                self.assertEqual([d.device_id for d in result.context["cl"].result_list], ["CHE-H01"])
        result = self.client.get(reverse("admin:devices_device_changelist"), {
            "status__exact": "Offline", "device_type__exact": "Server",
        })
        self.assertSetEqual({d.device_id for d in result.context["cl"].result_list},
                            {"CHE-H01", "CBE-H01"})
