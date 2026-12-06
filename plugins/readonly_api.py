"""Read-only API load scenarios (Rally plugin for this repository).

rally-openstack has read-only scenarios for only a few services; most "list"
scenarios create a resource in every iteration. These scenarios call only
list/show APIs of each service, so they create nothing and need no cleanup.
Each API call is a separate atomic action, shown in the report's Details tab.

Load with: rally --plugin-paths plugins task start ...
"""

from rally.task import atomic
from rally.task import validation

from rally_openstack.common import consts
from rally_openstack.task import scenario


class _ReadOnlyScenario(scenario.OpenStackScenario):
    """Base class: runs each list call as its own atomic action."""

    def _call(self, name, func, *args, **kwargs):
        with atomic.ActionTimer(self, name):
            result = func(*args, **kwargs)
            # Glance and Heat return paginating generators; consume them so
            # that every page is requested inside the timer.
            if hasattr(result, "__next__"):
                result = list(result)
            return result


@validation.add("required_services", services=[consts.Service.KEYSTONE])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.keystone", platform="openstack")
class Keystone(_ReadOnlyScenario):
    def run(self):
        """List Keystone projects, users, roles, services and endpoints."""
        ks = self.admin_clients("keystone")
        self._call("keystone.list_projects", ks.projects.list)
        self._call("keystone.list_users", ks.users.list)
        self._call("keystone.list_roles", ks.roles.list)
        self._call("keystone.list_services", ks.services.list)
        self._call("keystone.list_endpoints", ks.endpoints.list)


@validation.add("required_services", services=[consts.Service.NOVA])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.nova", platform="openstack")
class Nova(_ReadOnlyScenario):
    def run(self):
        """List Nova servers, flavors, keypairs, server groups, zones,
        hypervisors, services and aggregates."""
        nova = self.admin_clients("nova")
        self._call("nova.list_servers", nova.servers.list)
        self._call("nova.list_flavors", nova.flavors.list)
        self._call("nova.list_keypairs", nova.keypairs.list)
        self._call("nova.list_server_groups", nova.server_groups.list)
        self._call("nova.list_availability_zones",
                   nova.availability_zones.list)
        self._call("nova.list_hypervisors", nova.hypervisors.list)
        self._call("nova.list_services", nova.services.list)
        self._call("nova.list_aggregates", nova.aggregates.list)


@validation.add("required_services", services=[consts.Service.CINDER])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.cinder", platform="openstack")
class Cinder(_ReadOnlyScenario):
    def run(self):
        """List Cinder volumes, snapshots, backups, types, QoS specs,
        services and zones."""
        cinder = self.admin_clients("cinder")
        self._call("cinder.list_volumes", cinder.volumes.list)
        self._call("cinder.list_snapshots", cinder.volume_snapshots.list)
        self._call("cinder.list_backups", cinder.backups.list)
        self._call("cinder.list_types", cinder.volume_types.list)
        self._call("cinder.list_qos_specs", cinder.qos_specs.list)
        self._call("cinder.list_services", cinder.services.list)
        self._call("cinder.list_availability_zones",
                   cinder.availability_zones.list)


@validation.add("required_services", services=[consts.Service.NEUTRON])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.neutron", platform="openstack")
class Neutron(_ReadOnlyScenario):
    def run(self):
        """List Neutron networks, subnets, ports, routers, floating IPs,
        security groups and rules, agents and extensions."""
        neutron = self.admin_clients("neutron")
        self._call("neutron.list_networks", neutron.list_networks)
        self._call("neutron.list_subnets", neutron.list_subnets)
        self._call("neutron.list_ports", neutron.list_ports)
        self._call("neutron.list_routers", neutron.list_routers)
        self._call("neutron.list_floatingips", neutron.list_floatingips)
        self._call("neutron.list_security_groups",
                   neutron.list_security_groups)
        self._call("neutron.list_security_group_rules",
                   neutron.list_security_group_rules)
        self._call("neutron.list_agents", neutron.list_agents)
        self._call("neutron.list_extensions", neutron.list_extensions)


@validation.add("required_services", services=[consts.Service.GLANCE])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.glance", platform="openstack")
class Glance(_ReadOnlyScenario):
    def run(self):
        """List Glance images and stores."""
        glance = self.admin_clients("glance")
        self._call("glance.list_images", glance.images.list)
        self._call("glance.list_stores", glance.images.get_stores_info)


@validation.add("required_services", services=[consts.Service.HEAT])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.heat", platform="openstack")
class Heat(_ReadOnlyScenario):
    def run(self):
        """List Heat stacks, resource types, template versions and
        engine services."""
        heat = self.admin_clients("heat")
        self._call("heat.list_stacks", heat.stacks.list)
        self._call("heat.list_resource_types", heat.resource_types.list)
        self._call("heat.list_template_versions",
                   heat.template_versions.list)
        self._call("heat.list_services", heat.services.list)


@validation.add("required_services", services=[consts.Service.OCTAVIA])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.octavia", platform="openstack")
class Octavia(_ReadOnlyScenario):
    def run(self):
        """List Octavia load balancers, listeners, pools, health monitors,
        amphorae, providers and flavors."""
        octavia = self.admin_clients("octavia")
        self._call("octavia.list_load_balancers", octavia.load_balancer_list)
        self._call("octavia.list_listeners", octavia.listener_list)
        self._call("octavia.list_pools", octavia.pool_list)
        self._call("octavia.list_health_monitors",
                   octavia.health_monitor_list)
        self._call("octavia.list_amphorae", octavia.amphora_list)
        self._call("octavia.list_providers", octavia.provider_list)
        self._call("octavia.list_flavors", octavia.flavor_list)


@validation.add("required_services", services=[consts.Service.BARBICAN])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.barbican", platform="openstack")
class Barbican(_ReadOnlyScenario):
    def run(self):
        """List Barbican secrets, containers and orders."""
        barbican = self.admin_clients("barbican")
        self._call("barbican.list_secrets", barbican.secrets.list)
        self._call("barbican.list_containers", barbican.containers.list)
        self._call("barbican.list_orders", barbican.orders.list)


@validation.add("required_services", services=[consts.Service.GNOCCHI])
@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.gnocchi", platform="openstack")
class Gnocchi(_ReadOnlyScenario):
    def run(self):
        """List Gnocchi metrics, resources, resource types, archive
        policies and rules, and get the status."""
        gnocchi = self.admin_clients("gnocchi")
        self._call("gnocchi.list_metrics", gnocchi.metric.list)
        self._call("gnocchi.list_resources", gnocchi.resource.list)
        self._call("gnocchi.list_resource_types", gnocchi.resource_type.list)
        self._call("gnocchi.list_archive_policies",
                   gnocchi.archive_policy.list)
        self._call("gnocchi.list_archive_policy_rules",
                   gnocchi.archive_policy_rule.list)
        self._call("gnocchi.get_status", gnocchi.status.get)


@validation.add("required_platform", platform="openstack", admin=True)
@scenario.configure(name="ReadOnlyAPI.placement", platform="openstack")
class Placement(_ReadOnlyScenario):
    def run(self):
        """List Placement resource providers, resource classes and traits.

        rally-openstack has no Placement client, so the REST API is called
        through the authenticated Keystone session.
        """
        session = self._admin_clients.keystone.get_session()[0]
        interface = (self._admin_clients.credential.endpoint_type
                     or "public")
        kwargs = {
            "endpoint_filter": {"service_type": "placement",
                                "interface": interface},
            # 1.6 is the minimum microversion for /traits.
            "headers": {"OpenStack-API-Version": "placement 1.6"},
        }
        self._call("placement.list_resource_providers",
                   session.get, "/resource_providers", **kwargs)
        self._call("placement.list_resource_classes",
                   session.get, "/resource_classes", **kwargs)
        self._call("placement.list_traits", session.get, "/traits", **kwargs)
