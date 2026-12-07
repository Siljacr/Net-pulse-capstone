from django.shortcuts import render

from django.db.models import Q

from .models import Device


def dashboard(request):
	context = {
		'total_devices': Device.objects.count(),
		'online_devices': Device.objects.filter(status=Device.Status.ONLINE).count(),
		'offline_devices': Device.objects.filter(status=Device.Status.OFFLINE).count(),
		'location_count': Device.objects.values('location').distinct().count(),
	}
	return render(request, 'devices/dashboard.html', context)


def device_list(request):
	search = request.GET.get('search', '').strip()
	device_type = request.GET.get('device_type', '')
	status = request.GET.get('status', '')

	valid_device_types = {value for value, _label in Device.DeviceType.choices}
	valid_statuses = {value for value, _label in Device.Status.choices}
	if device_type not in valid_device_types:
		device_type = ''
	if status not in valid_statuses:
		status = ''

	devices = Device.objects.all()
	if search:
		devices = devices.filter(
			Q(device_name__icontains=search)
			| Q(device_id__icontains=search)
			| Q(ip_address__icontains=search)
			| Q(location__icontains=search)
		)
	if device_type:
		devices = devices.filter(device_type=device_type)
	if status:
		devices = devices.filter(status=status)

	context = {
		'devices': devices.order_by('device_id'),
		'search': search,
		'selected_device_type': device_type,
		'selected_status': status,
		'device_types': Device.DeviceType.choices,
		'statuses': Device.Status.choices,
	}
	return render(request, 'devices/device_list.html', context)
