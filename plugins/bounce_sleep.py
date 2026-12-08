"""NovaServers.boot_and_bounce_server with a "sleep" action (Rally plugin for
this repository).

The stock scenario runs its actions back to back, and each action ends when
Nova reports ACTIVE, before the guest OS has booted. An action that asks the
guest to shut down (stop, soft reboot, rescue, shelve) right after the guest
was (re)started can be missed by a guest that is still booting, and its
duration then includes guest boot time or Nova's fallback timeout. A "sleep"
action between them lets the guest finish booting.

{"sleep": N} waits N seconds. Rally records the sleep as idle time
(sleep_between), so it is not added to any atomic action duration.

Load with: rally --plugin-paths plugins task start ...
"""

import copy

from rally.task import types
from rally.task import validation

from rally_openstack.common import consts
from rally_openstack.task import scenario
from rally_openstack.task.scenarios.nova import servers


@types.convert(image={"type": "glance_image"},
               flavor={"type": "nova_flavor"})
@validation.add("image_valid_on_flavor", flavor_param="flavor",
                image_param="image")
@validation.add("required_services", services=[consts.Service.NOVA])
@validation.add("required_platform", platform="openstack", users=True)
@scenario.configure(context={"cleanup@openstack": ["nova"]},
                    name="CustomNovaServers.boot_and_bounce_server",
                    platform="openstack")
class BootAndBounceServerWithSleep(servers.BootAndBounceServer):
    """Boot a server, run actions with optional sleeps, then delete it.

    Same as NovaServers.boot_and_bounce_server, plus the "sleep" action:
    {"sleep": N} waits N seconds before the next action.
    """

    def _bind_actions(self):
        builder = super()._bind_actions()
        # ActionBuilder shares its schema dict across instances;
        # copy it so "sleep" is added only to this builder.
        builder.schema = copy.deepcopy(builder.schema)
        builder.schema["items"]["properties"]["sleep"] = dict(
            builder.ITEM_TEMPLATE)
        builder.bind_action("sleep", self._sleep_one_second)
        return builder

    def _sleep_one_second(self, server):
        self.sleep_between(1)
