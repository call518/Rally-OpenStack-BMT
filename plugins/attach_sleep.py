"""CinderVolumes attach/detach scenarios with a sleep after boot (Rally
plugin for this repository).

The stock scenarios attach and detach a volume as soon as Nova reports the
server ACTIVE, before the guest OS has booted. Detaching asks the guest to
release the device, and a guest that is still booting can miss the request,
so the measured detach time then includes guest boot time or Nova's detach
retries. These scenarios add min_sleep/max_sleep after the boot, like
Rally's own NovaServers volume scenarios. Rally records the sleep as idle
time (sleep_between), so it is not added to any atomic action duration.

Load with: rally --plugin-paths plugins task start ...
"""

import random

from rally.task import types
from rally.task import validation

from rally_openstack.common import consts
from rally_openstack.task import scenario
from rally_openstack.task.scenarios.cinder import volumes


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"})
@validation.add("restricted_parameters", param_names=["name", "display_name"],
                subdict="create_volume_params")
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("required_services", services=[consts.Service.NOVA,
                                               consts.Service.CINDER])
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(context={"cleanup@openstack": ["cinder", "nova"]},
                    name="CustomCinderVolumes.create_and_attach_volume",
                    platform="openstack")
class CreateAndAttachVolumeWithSleep(volumes.CreateAndAttachVolume):

    def run(self, size, image, flavor, min_sleep=0, max_sleep=0,
            create_volume_params=None, force_delete=False,
            create_vm_params=None):
        """Boot a server, sleep, attach a volume, detach it, delete both.

        Same as CinderVolumes.create_and_attach_volume (without its
        deprecated **kwargs), plus a sleep of a random duration from
        [min_sleep, max_sleep] seconds after the boot.

        :param size: volume size (integer, in GB) or dictionary, must
                     contain two values: min - minimum size volumes will be
                     created as; max - maximum size volumes will be
                     created as.
        :param image: Glance image name to use for the VM
        :param flavor: VM flavor name
        :param min_sleep: minimum sleep time in seconds (non-negative)
        :param max_sleep: maximum sleep time in seconds (non-negative)
        :param create_volume_params: optional arguments for volume creation
        :param force_delete: True if force_delete should be used
        :param create_vm_params: optional arguments for VM creation
        """
        server = self._boot_server(image, flavor, **(create_vm_params or {}))
        self.sleep_between(min_sleep, max_sleep)
        volume = self.cinder.create_volume(size,
                                           **(create_volume_params or {}))
        self._attach_volume(server, volume)
        self._detach_volume(server, volume)
        self.cinder.delete_volume(volume)
        self._delete_server(server, force=force_delete)


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"})
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("restricted_parameters", param_names=["name", "display_name"],
                subdict="create_vm_params")
@validation.add("restricted_parameters", param_names=["name", "display_name"])
@validation.add("required_services", services=[consts.Service.NOVA,
                                               consts.Service.CINDER])
@validation.add("volume_type_exists", param_name="volume_type", nullable=True)
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(
    context={"cleanup@openstack": ["cinder", "nova"]},
    name="CustomCinderVolumes.create_snapshot_and_attach_volume",
    platform="openstack")
class CreateSnapshotAndAttachVolumeWithSleep(
        volumes.CreateSnapshotAndAttachVolume):

    def run(self, image, flavor, volume_type=None, size=None, min_sleep=0,
            max_sleep=0, create_vm_params=None, **kwargs):
        """Create a volume and its snapshot, boot a server, sleep, attach
        the volume, detach it, and delete everything.

        Same as CinderVolumes.create_snapshot_and_attach_volume, plus a
        sleep of a random duration from [min_sleep, max_sleep] seconds
        after the boot.

        :param image: Glance image name to use for the VM
        :param flavor: VM flavor name
        :param volume_type: name of volume type to use
        :param size: volume size - dictionary, contains two values:
                        min - minimum size volumes will be created as;
                        max - maximum size volumes will be created as.
                     default values: {"min": 1, "max": 5}
        :param min_sleep: minimum sleep time in seconds (non-negative)
        :param max_sleep: maximum sleep time in seconds (non-negative)
        :param create_vm_params: optional arguments for VM creation
        :param kwargs: optional arguments for snapshot creation
        """
        if size is None:
            size = {"min": 1, "max": 5}
        volume = self.cinder.create_volume(size, volume_type=volume_type)
        snapshot = self.cinder.create_snapshot(volume.id, force=False,
                                               **kwargs)
        server = self._boot_server(image, flavor, **(create_vm_params or {}))
        self.sleep_between(min_sleep, max_sleep)
        self._attach_volume(server, volume)
        self._detach_volume(server, volume)
        self.cinder.delete_snapshot(snapshot)
        self.cinder.delete_volume(volume)
        self._delete_server(server)


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"})
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("required_services", services=[consts.Service.NOVA,
                                               consts.Service.CINDER])
@validation.add("restricted_parameters", param_names=["name", "display_name"],
                subdict="create_volume_kwargs")
@validation.add("restricted_parameters", param_names=["name", "display_name"],
                subdict="create_snapshot_kwargs")
@validation.add("restricted_parameters", param_names=["name", "display_name"],
                subdict="create_vm_params")
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(
    context={"cleanup@openstack": ["cinder", "nova"]},
    name="CustomCinderVolumes.create_nested_snapshots_and_attach_volume",
    platform="openstack")
class CreateNestedSnapshotsAndAttachVolumeWithSleep(
        volumes.CreateNestedSnapshotsAndAttachVolume):

    def run(self, image, flavor, size=None, nested_level=1, min_sleep=0,
            max_sleep=0, create_volume_kwargs=None,
            create_snapshot_kwargs=None, create_vm_params=None):
        """Boot a server, sleep, then create nested volumes and snapshots,
        attach and detach them, and delete everything.

        Same as CinderVolumes.create_nested_snapshots_and_attach_volume,
        plus a sleep of a random duration from [min_sleep, max_sleep]
        seconds after the boot.

        :param image: Glance image name to use for the VM
        :param flavor: VM flavor name
        :param size: volume size - dictionary, contains two values:
                        min - minimum size volumes will be created as;
                        max - maximum size volumes will be created as.
                     default values: {"min": 1, "max": 5}
        :param nested_level: amount of nested levels
        :param min_sleep: minimum sleep time in seconds (non-negative)
        :param max_sleep: maximum sleep time in seconds (non-negative)
        :param create_volume_kwargs: optional args to create a volume
        :param create_snapshot_kwargs: optional args to create a snapshot
        :param create_vm_params: optional arguments for VM creation
        """
        if size is None:
            size = {"min": 1, "max": 5}
        # The volume size must not be smaller than the snapshot size, so
        # every volume gets the same size.
        size = random.randint(size["min"], size["max"])
        create_volume_kwargs = create_volume_kwargs or {}
        create_snapshot_kwargs = create_snapshot_kwargs or {}

        server = self._boot_server(image, flavor, **(create_vm_params or {}))
        self.sleep_between(min_sleep, max_sleep)
        source_vol = self.cinder.create_volume(size, **create_volume_kwargs)
        snapshot = self.cinder.create_snapshot(source_vol.id, force=False,
                                               **create_snapshot_kwargs)
        self._attach_volume(server, source_vol)

        nes_objs = [(server, source_vol, snapshot)]
        for i in range(nested_level - 1):
            volume = self.cinder.create_volume(size, snapshot_id=snapshot.id)
            snapshot = self.cinder.create_snapshot(volume.id, force=False,
                                                   **create_snapshot_kwargs)
            self._attach_volume(server, volume)
            nes_objs.append((server, volume, snapshot))

        nes_objs.reverse()
        for server, volume, snapshot in nes_objs:
            self._detach_volume(server, volume)
            self.cinder.delete_snapshot(snapshot)
            self.cinder.delete_volume(volume)
        self._delete_server(server)
