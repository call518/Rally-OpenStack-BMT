"""NovaServers resize scenarios with a sleep after each guest (re)start
(Rally plugin for this repository).

The stock scenarios resize (or stop) the server as soon as Nova reports it
ACTIVE, before the guest OS has booted. Resize and stop ask the guest to
shut down, and a guest that is still booting can miss the request, so the
measured time then includes guest boot time or Nova's shutdown timeout.
resize_server and resize_shutoff_server add min_sleep/max_sleep after the
boot, like Rally's own volume resize scenarios (e.g.
NovaServers.boot_server_from_volume_and_resize).

NovaServers.boot_server_attach_created_volume_and_resize already sleeps
before the resize, but detaches the volume right after the resize, which
restarted the guest; detaching asks the guest to release the device. Its
version here sleeps again before the detach.

Rally records the sleep as idle time (sleep_between), so it is not added to
any atomic action duration.

Load with: rally --plugin-paths plugins task start ...
"""

from rally.task import types
from rally.task import validation

from rally_openstack.common import consts
from rally_openstack.task import scenario
from rally_openstack.task.scenarios.nova import servers


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"},
               to_flavor={"type": "nova_flavor"})
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("required_services", services=[consts.Service.NOVA])
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(context={"cleanup@openstack": ["nova"]},
                    name="CustomNovaServers.resize_server",
                    platform="openstack")
class ResizeServerWithSleep(servers.ResizeServer):

    def run(self, image, flavor, to_flavor, min_sleep=0, max_sleep=0,
            confirm=True, force_delete=False, **kwargs):
        """Boot a server, sleep, then resize and delete it.

        Same as NovaServers.resize_server, plus a sleep of a random duration
        from [min_sleep, max_sleep] seconds between the boot and the resize.

        :param image: image to be used to boot an instance
        :param flavor: flavor to be used to boot an instance
        :param to_flavor: flavor to be used to resize the booted instance
        :param min_sleep: minimum sleep time in seconds (non-negative)
        :param max_sleep: maximum sleep time in seconds (non-negative)
        :param confirm: True to confirm the resize, False to revert it
        :param force_delete: True if force_delete should be used
        :param kwargs: optional additional arguments for server creation
        """
        server = self._boot_server(image, flavor, **kwargs)
        self.sleep_between(min_sleep, max_sleep)
        self._resize(server, to_flavor)
        if confirm:
            self._resize_confirm(server)
        else:
            self._resize_revert(server)
        self._delete_server(server, force=force_delete)


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"},
               to_flavor={"type": "nova_flavor"})
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("required_services", services=[consts.Service.NOVA])
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(context={"cleanup@openstack": ["nova"]},
                    name="CustomNovaServers.resize_shutoff_server",
                    platform="openstack")
class ResizeShutoffServerWithSleep(servers.ResizeShutoffServer):

    def run(self, image, flavor, to_flavor, min_sleep=0, max_sleep=0,
            confirm=True, force_delete=False, **kwargs):
        """Boot a server, sleep, stop it, then resize and delete it.

        Same as NovaServers.resize_shutoff_server, plus a sleep of a random
        duration from [min_sleep, max_sleep] seconds between the boot and
        the stop.

        :param image: image to be used to boot an instance
        :param flavor: flavor to be used to boot an instance
        :param to_flavor: flavor to be used to resize the booted instance
        :param min_sleep: minimum sleep time in seconds (non-negative)
        :param max_sleep: maximum sleep time in seconds (non-negative)
        :param confirm: True to confirm the resize, False to revert it
        :param force_delete: True if force_delete should be used
        :param kwargs: optional additional arguments for server creation
        """
        server = self._boot_server(image, flavor, **kwargs)
        self.sleep_between(min_sleep, max_sleep)
        self._stop_server(server)
        self._resize(server, to_flavor)
        if confirm:
            self._resize_confirm(server, "SHUTOFF")
        else:
            self._resize_revert(server, "SHUTOFF")
        self._delete_server(server, force=force_delete)


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"},
               to_flavor={"type": "nova_flavor"})
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("required_services", services=[consts.Service.NOVA,
                                               consts.Service.CINDER])
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(
    context={"cleanup@openstack": ["cinder", "nova"]},
    name="CustomNovaServers.boot_server_attach_created_volume_and_resize",
    platform="openstack")
class BootServerAttachCreatedVolumeAndResizeWithSleep(
        servers.BootServerAttachCreatedVolumeAndResize):

    def run(self, image, flavor, to_flavor, volume_size, min_sleep=0,
            max_sleep=0, force_delete=False, confirm=True, do_delete=True,
            boot_server_kwargs=None, create_volume_kwargs=None):
        """Boot a server, attach a volume, sleep, resize, sleep, detach the
        volume, and delete both.

        Same as NovaServers.boot_server_attach_created_volume_and_resize,
        plus a second sleep of a random duration from [min_sleep, max_sleep]
        seconds between the resize confirm (or revert), after which the
        guest is booting again, and the detach.

        :param image: Glance image name to use for the VM
        :param flavor: VM flavor name
        :param to_flavor: flavor to be used to resize the booted instance
        :param volume_size: volume size (in GB)
        :param min_sleep: minimum sleep time in seconds (non-negative)
        :param max_sleep: maximum sleep time in seconds (non-negative)
        :param force_delete: True if force_delete should be used
        :param confirm: True to confirm the resize, False to revert it
        :param do_delete: True to delete the resources here, False to leave
                          them to Rally's cleanup (then nothing is detached
                          and there is no second sleep)
        :param boot_server_kwargs: optional arguments for VM creation
        :param create_volume_kwargs: optional arguments for volume creation
        """
        boot_server_kwargs = boot_server_kwargs or {}
        create_volume_kwargs = create_volume_kwargs or {}

        server = self._boot_server(image, flavor, **boot_server_kwargs)
        volume = self.cinder.create_volume(volume_size, **create_volume_kwargs)

        self._attach_volume(server, volume)
        self.sleep_between(min_sleep, max_sleep)
        self._resize(server, to_flavor)

        if confirm:
            self._resize_confirm(server)
        else:
            self._resize_revert(server)

        if do_delete:
            self.sleep_between(min_sleep, max_sleep)
            self._detach_volume(server, volume)
            self.cinder.delete_volume(volume)
            self._delete_server(server, force=force_delete)
