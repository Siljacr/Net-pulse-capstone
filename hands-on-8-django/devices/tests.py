from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from io import StringIO

from .models import Device


class DeviceModelTests(TestCase):
	def make_device(self, **overrides):
		values = {
			'device_id': 'RTR-001',
			'device_name': 'Chennai Edge Router',
			'device_type': Device.DeviceType.ROUTER,
			'ip_address': '10.80.1.1',
			'location': 'Chennai',
		}
		values.update(overrides)
		return Device.objects.create(**values)

	def test_status_defaults_to_online_and_created_at_is_set(self):
		device = self.make_device()

		self.assertEqual(device.status, Device.Status.ONLINE)
		self.assertIsNotNone(device.created_at)

	def test_device_id_must_be_unique(self):
		self.make_device()

		with self.assertRaises(IntegrityError):
			with transaction.atomic():
				self.make_device(device_name='Duplicate ID')

	def test_string_representation_is_readable(self):
		device = self.make_device()

		self.assertEqual(str(device), 'RTR-001 - Chennai Edge Router')

	def test_device_is_registered_with_expected_admin_controls(self):
		self.assertTrue(admin.site.is_registered(Device))
		device_admin = admin.site._registry[Device]

		self.assertEqual(
			device_admin.list_display,
			('device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location'),
		)
		self.assertEqual(device_admin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(device_admin.list_filter, ('device_type', 'status'))
		self.assertEqual(device_admin.ordering, ('device_id',))


class DeviceDashboardTests(TestCase):
	def add_device(self, **overrides):
		values = {
			'device_id': f'DEV-{Device.objects.count() + 1:03}',
			'device_name': 'Sample Device',
			'device_type': Device.DeviceType.ROUTER,
			'ip_address': f'10.81.0.{Device.objects.count() + 1}',
			'status': Device.Status.ONLINE,
			'location': 'Chennai',
		}
		values.update(overrides)
		return Device.objects.create(**values)

	def test_dashboard_counts_devices_and_distinct_locations(self):
		self.add_device(device_name='Router One', location='Chennai')
		self.add_device(
			device_name='Switch Two',
			device_type=Device.DeviceType.SWITCH,
			status=Device.Status.OFFLINE,
			location='Bengaluru',
		)
		self.add_device(device_name='Server Three', location='Chennai')

		response = self.client.get(reverse('devices:dashboard'))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['total_devices'], 3)
		self.assertEqual(response.context['online_devices'], 2)
		self.assertEqual(response.context['offline_devices'], 1)
		self.assertEqual(response.context['location_count'], 2)

	def test_empty_dashboard_shows_zero_counts(self):
		response = self.client.get(reverse('devices:dashboard'))

		self.assertEqual(response.context['total_devices'], 0)
		self.assertEqual(response.context['online_devices'], 0)
		self.assertEqual(response.context['offline_devices'], 0)
		self.assertEqual(response.context['location_count'], 0)

	def test_inventory_lists_model_fields_and_admin_add_link(self):
		self.add_device(
			device_id='RTR-021',
			device_name='Chennai Core Router',
			ip_address='10.81.0.21',
		)

		response = self.client.get(reverse('devices:inventory'))

		self.assertContains(response, 'RTR-021')
		self.assertContains(response, 'Chennai Core Router')
		self.assertContains(response, '10.81.0.21')
		self.assertContains(response, 'Device ID')
		self.assertContains(response, 'Created')
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_matches_name_id_ip_and_location(self):
		self.add_device(
			device_id='RTR-FIND',
			device_name='Chennai Core Router',
			ip_address='10.81.0.41',
			location='Chennai',
		)
		self.add_device(
			device_id='SRV-OTHER',
			device_name='Mumbai Archive Server',
			device_type=Device.DeviceType.SERVER,
			ip_address='10.81.0.42',
			location='Mumbai',
		)

		for query in ('Core Router', 'RTR-FIND', '10.81.0.41', 'Chennai'):
			with self.subTest(query=query):
				response = self.client.get(reverse('devices:inventory'), {'search': query})
				self.assertContains(response, 'Chennai Core Router')
				self.assertNotContains(response, 'Mumbai Archive Server')

	def test_type_and_status_filters_can_be_combined(self):
		self.add_device(device_type=Device.DeviceType.ROUTER, status=Device.Status.ONLINE)
		self.add_device(device_type=Device.DeviceType.SWITCH, status=Device.Status.OFFLINE)
		self.add_device(device_type=Device.DeviceType.SERVER, status=Device.Status.OFFLINE)

		response = self.client.get(
			reverse('devices:inventory'),
			{'device_type': Device.DeviceType.SWITCH, 'status': Device.Status.OFFLINE},
		)

		self.assertEqual(len(response.context['devices']), 1)
		self.assertEqual(response.context['devices'][0].device_type, Device.DeviceType.SWITCH)
		self.assertEqual(response.context['devices'][0].status, Device.Status.OFFLINE)

	def test_inventory_has_an_empty_state(self):
		response = self.client.get(reverse('devices:inventory'))

		self.assertContains(response, 'No devices match these filters.')


class SeedDevicesCommandTests(TestCase):
	def test_seed_is_idempotent_and_has_expected_distribution(self):
		first_output = StringIO()
		second_output = StringIO()

		call_command('seed_devices', stdout=first_output)
		call_command('seed_devices', stdout=second_output)

		self.assertIn('Created: 15; existing: 0; current total: 15', first_output.getvalue())
		self.assertIn('Created: 0; existing: 15; current total: 15', second_output.getvalue())
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type, _label in Device.DeviceType.choices:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)

	def test_seed_does_not_overwrite_existing_learner_record(self):
		existing = Device.objects.create(
			device_id='RTR-001',
			device_name='Learner-owned router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.10.1',
			status=Device.Status.OFFLINE,
			location='Learner site',
		)
		output = StringIO()

		call_command('seed_devices', stdout=output)

		existing.refresh_from_db()
		self.assertIn('Created: 14; existing: 1; current total: 15', output.getvalue())
		self.assertEqual(existing.device_name, 'Learner-owned router')
		self.assertEqual(existing.status, Device.Status.OFFLINE)
		self.assertEqual(existing.location, 'Learner site')
