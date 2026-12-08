# Rally-OpenStack-BMT

A single [Rally](https://rally.readthedocs.io/) task that runs functional and
performance tests against every OpenStack service of a cloud. It is developed
and run against a Kolla-Ansible cloud (environment `OpenStack-Kolla-Single`).

## Files

| Path | Purpose |
|---|---|
| `rally-openstack-task.jinja.template` | The task (Rally task format v2, Jinja2 template); copy it to `tasks/` to run it |
| `tasks/` | Your copies of the task, one per test setup (git-ignored) |
| `templates/heat/` | Heat templates used by the Heat workloads |
| `plugins/` | Custom Rally scenarios: the read-only API load (`ReadOnlyAPI.*`), the server bounce with a `sleep` action (`CustomNovaServers.boot_and_bounce_server`), and server resize and volume attach/detach with a sleep after the guest boots (`CustomNovaServers.resize_server`, `resize_shutoff_server`, `boot_server_attach_created_volume_and_resize`; `CustomCinderVolumes.create_and_attach_volume`, `create_snapshot_and_attach_volume`, `create_nested_snapshots_and_attach_volume`) |
| `bin/rally-task` | Wrapper around `rally task` (reports) and the cleanup of leftovers (see [rally-task](#rally-task), [Cleanup](#cleanup)) |
| `bin/gen-workload-table` | Generates the [workload appendix](#appendix-workloads) from the task |
| `ToDo.md`, `ToDo.ko.md` | Open issues of the task |
| `env.yaml.template` | Sample Rally environment spec |
| `rally.conf.template` | Sample Rally configuration (database location) |
| `img/` | Report screenshots used in this README |

`env.yaml` (credentials), `rally.sqlite`, `index.html` and the task copies
in `tasks/` are git-ignored.
Additional environment specs named `env*.yaml` (e.g. `env.prod.yaml`) are
git-ignored too.

## Requirements

- Python 3.11 or later with `rally-openstack` in `.venv` (it installs `rally`
  as a dependency). Tested with rally-openstack 4.1.0 and rally 5.2.0; other
  versions may rename or change scenarios.
- Network access from the Rally host to the cloud APIs, including the Heat CFN
  API (`heat-api-cfn`, port 8000), which the autoscaling workloads call
- Admin credentials for the cloud
- A web server to view HTML reports in a browser (optional)

## Setup

```bash
# 1. Virtual environment
uv venv --seed --python 3.12 .venv
uv pip install --python .venv rally-openstack pre-commit
source .venv/bin/activate

# 2. Rally database location
#    Without a config file Rally uses /tmp/rally.sqlite ($TMPDIR if set), which
#    a reboot or temp cleanup can delete.
mkdir -p ~/.rally
cp rally.conf.template ~/.rally/rally.conf
#    set "connection" to the absolute path of the rally.sqlite file to use,
#    with FOUR slashes: sqlite:////abs/path/rally.sqlite
#    (three slashes make the path relative to the current directory)
rally db create            # only for a new, empty database

# 3. Environment
cp env.yaml.template env.yaml
#    fill in auth_url, passwords and users
rally env create --name OpenStack-Kolla-Single --spec env.yaml
rally env check

# 4. Task
cp rally-openstack-task.jinja.template tasks/my-cloud.jinja
#    one copy per test setup, any name, e.g. tasks/cirros.jinja
```

The commands below run the copy `tasks/my-cloud.jinja`; give another
copy's path to run that one. Change values with `--task-args` (see
[Task arguments](#task-arguments)) or in the copy. After pulling a new
version, compare the copy with the template
(`diff rally-openstack-task.jinja.template tasks/my-cloud.jinja`)
and copy again or merge.

## Usage

Run from the repository root with the venv activated: Heat template and plugin
paths are relative to the current directory.

```bash
rally --plugin-paths plugins task validate tasks/my-cloud.jinja
rally --plugin-paths plugins task start tasks/my-cloud.jinja
rally task report --out tasks/my-cloud.html    # report of the last task
./bin/rally-task cleanup                          # check for leftovers
```

`./bin/rally-task cleanup` lists resources the run left behind; see
[Cleanup](#cleanup) before deleting them with `--delete`.

`--plugin-paths plugins` loads the custom scenarios in `plugins/` (the
environment variable `RALLY_PLUGIN_PATHS=plugins` does the same). Without it,
validation fails with "There is no Scenario plugin `ReadOnlyAPI.keystone`".

`rally task start` exits with 0 on success and 2 on an SLA failure.
`rally task report` without a UUID uses the last started task; for another
one, run `rally task report <task-uuid> --out <file>` (`rally task list`
shows the UUIDs).

### rally-task

`bin/rally-task` (Python) is this repository's wrapper around
`rally task`, not part of Rally. Running the task through it is optional;
its `cleanup` and `cleanup-force` commands are the way to remove leftovers
(see [Cleanup](#cleanup)). It passes its arguments (except its own options)
to `rally task` and adds this repository's `plugins/` to
`RALLY_PLUGIN_PATHS`, so `--plugin-paths` is not needed. After
`start`/`restart` it writes the report to a web root (default
`/var/www/html`, override with `RALLY_TASK_WEB_ROOT`) in two formats with the
same name, `<task file name without extensions>-<start time>.html` and
`.json`.

- The start time is in UTC (`2026-12-06T15-54-48UTC`: ISO 8601 with `-`
  instead of `:`, which breaks file names on Windows, `scp`/`tar` arguments
  and relative URLs), so earlier reports are kept.
- The JSON file (about four times the size of the HTML) rebuilds the report
  without the Rally database: `rally task report <file>.json --out <file>.html`.
- `--index` (the wrapper's own option, not passed to Rally) also links
  `index.html` in the web root to the HTML file. Without it, `index.html` is
  not created or changed.
- `--cleanup` / `--cleanup-force` (the wrapper's own options) run
  `cleanup --delete` / `cleanup-force --delete` at the very end, after
  the report, whatever the outcome of the task, with the run's `--env` if
  given. They delete leftovers of every run, not only this one (see
  [Cleanup](#cleanup)); do not use them while another task runs against the
  same cloud. If the task and report succeed but the cleanup fails or leaves
  resources, the exit code is 1.
- A task file given without a command is refused.

Run it from the repository root with the venv activated, like `rally`;
`./bin/rally-task --help` describes it.

```bash
./bin/rally-task start tasks/my-cloud.jinja                # → /var/www/html/my-cloud-2026-12-06T15-54-48UTC.{html,json}
./bin/rally-task start --index tasks/my-cloud.jinja        # same, and index.html → the HTML file
./bin/rally-task start --cleanup tasks/my-cloud.jinja      # same, then cleanup --delete
./bin/rally-task start --cleanup-force tasks/my-cloud.jinja  # same, then cleanup-force --delete
```

### Task arguments

Pass with `--task-args '{"name": value, ...}'`.

| Argument | Default | Meaning |
|---|---|---|
| `image_name` | `cirros-0.6.3-x86_64` | Image for servers |
| `flavor_name` | `m1.tiny` | Flavor for servers |
| `resize_flavor_name` | `m1.small` | Flavor the resize workloads resize servers to; larger than `flavor_name`, disk included |
| `image_ssh_username` | `cirros` | SSH user of the image |
| `floating_network` | `public-external-net` | External network |
| `glance_image_location` | CirrOS 0.6.3 download URL | qcow2 image the Glance workloads upload: an http(s) URL or a local file path on the host running Rally |
| `guest_boot_wait` | `60` | Seconds the server bounce, resize and volume detach workloads wait for the guest to boot before a stop, soft reboot, rescue, shelve, resize or volume detach; at least the time the image takes from ACTIVE to its login prompt |

Load arguments are described in [Load](#load).

Switches (`true` runs, `false` skips):

| Switch | Default |
|---|---|
| `enable_keystone`, `enable_token_validation`, `enable_nova`, `enable_cinder`, `enable_neutron`, `enable_glance`, `enable_heat`, `enable_octavia`, `enable_barbican`, `enable_gnocchi`, `enable_vm_data_plane`, `enable_quotas`, `enable_api_read` | `true` |
| `enable_nova_aggregate_hosts` | `false` |

`enable_nova_aggregate_hosts` temporarily adds the real compute host to a
test aggregate (availability zone `nova`). Running servers are not affected,
but a failed cleanup leaves the host in that aggregate. It runs only when
`enable_nova` is also true.

`enable_api_read` runs the read-only API load (needs the plugins); each of its
workloads also follows the switch of its service (Placement follows
`enable_nova`).

```bash
rally --plugin-paths plugins task start tasks/my-cloud.jinja --task-args '{"enable_heat": false, "enable_octavia": false}'
```

## Load

The defaults are a light load sized for a small test cloud: about 2,000
iterations in total, at most 10 concurrent API requests, and at most 4
resources of one kind alive at a time. `times` is the number of iterations of
a workload; `concurrency` is how many iterations run at once.

| Group | Arguments (default) | Workloads | Load per workload |
|---|---|---|---|
| Functional `[F]` | `func_times` (2) | 85 workloads (34 more fixed at 1) | `func_times` iterations, 1 at a time |
| API throughput `[P]` | `api_times` (100), `api_concurrency` (10) | Keystone token issue and validate, Nova and Glance list, Barbican secret and Gnocchi metric create/delete (6); read-only API load of Keystone, Nova, Placement, Cinder, Neutron, Glance, Heat, Octavia, Barbican, Gnocchi (10) | 100 iterations, 10 at a time |
| Resource lifecycle `[P]` | `perf_times` (20), `perf_concurrency` (4) | Server boot, volume create (empty, from image), network, port, floating IP, image upload, Heat stack (8) | 20 iterations, 4 at a time |
| | `router_concurrency` (2) | Router create/delete | `perf_times` iterations, 2 at a time |
| | `bfv_times` (15) | Boot from volume | 15 iterations, `perf_concurrency` at a time |
| | `multi_boot_times` (5), `multi_boot_count` (4) | Several servers in one boot request | 5 requests of 4 servers, 1 at a time |
| Load balancer `[P]` | `lb_times` (2) | Octavia load balancer create/delete | 2 iterations, 1 at a time |
| Guest I/O `[P]` | `func_times` (2) | `dd` write/read in a guest | 2 iterations, 1 at a time |

### Sizing for a larger cloud

- Concurrency sets the peak load; `times` sets the sample size. Keep `times`
  at least 5 to 10 times the concurrency so the percentiles are meaningful.
- `api_concurrency`: scale with the number of API workers and controllers.
- `perf_concurrency`, `router_concurrency`, `multi_boot_count`: each in-flight
  iteration holds servers, volumes, networks or routers. The compute capacity
  (in `flavor_name` units) and the quotas of the environment's project must
  cover the concurrency plus the existing resources.
- `bfv_times`: its volumes are deleted only when the workload ends, so
  `bfv_times` plus the existing volumes must fit the volume quota.
- Raise the project quotas before raising these values.

Example for a multi-node cloud with raised quotas:

```bash
rally --plugin-paths plugins task start tasks/my-cloud.jinja --task-args '{
  "api_times": 500, "api_concurrency": 50,
  "perf_times": 100, "perf_concurrency": 20, "router_concurrency": 10,
  "bfv_times": 50, "multi_boot_count": 10}'
```

## Reading results

Create the HTML report with `rally task report` (see [Usage](#usage)).

- **SLA**: every workload uses `failure_rate: max 0`. A pass means every
  iteration succeeded; it says nothing about speed. An SLA failure makes
  `rally task start` exit with code 2.
- **Speed**: each workload shows "Load duration", "Full duration" and the
  "Total durations" table (Min, Median, 90%ile, 95%ile, Max, Avg, Success,
  Count) for the whole iteration and for each atomic action (one API call or
  wait).
- No duration limits are set, because they depend on the cloud. Judge speed
  against a baseline: run the task once with the same task arguments, keep its
  UUID, and compare later runs with it.

```bash
rally task list                                          # find task UUIDs
rally task report <baseline-uuid> <new-uuid> --out compare.html
rally task trends <uuid> <uuid> ... --out trends.html
```

Once a baseline exists, duration limits can be added to a workload's `sla`
(`max_avg_duration`, `max_seconds_per_iteration`).

### Example report

From a run of this task with the default arguments.

**Task overview**: one row per workload with its durations, iteration count,
errors and SLA result (✔ or ✖). Select a workload in the left menu to open it.

![Task overview](img/report-task-overview.png)

**Workload, Overview tab**: `NovaServers.boot_and_delete_server`, a `[P]`
workload with `perf_times` 20 and `perf_concurrency` 4.

- Load duration 49.7 s is the time of the 20 iterations; Full duration 63.0 s
  also includes context setup and cleanup (here the temporary network).
- SLA `failure_rate` passed: 0 of 20 iterations failed.
- Total durations: booting a server took 6.7 s (median) and 8.9 s (95%ile);
  deleting it 2.4 s (median).
- Load Profile: 4 iterations ran in parallel for most of the run, matching
  `perf_concurrency`.

![Workload overview](img/report-workload-overview.png)

**Workload, Details tab**: each atomic action per iteration and its share of
the total time (`nova.boot_server` 75%, `nova.delete_server` 25%). Use it to
find which API call is slow.

![Workload details](img/report-workload-details.png)

A failed workload also has a **Failures** tab with the error type and message
of each failed iteration.

## Coverage

148 workloads by default: Keystone, Nova, Cinder, Neutron, Glance, Heat,
Octavia, Barbican, Gnocchi, quotas, and the VM data plane (boot, floating IP,
SSH, metadata, dd load). `[F]` workloads check that features work; `[P]`
workloads measure duration. Every workload has the SLA `failure_rate: max 0`.

The read-only API load (`ReadOnlyAPI.*` in `plugins/readonly_api.py`) adds
what rally-openstack lacks: for each service, one iteration calls its
list/show APIs as admin (e.g. Neutron networks, ports, routers, agents;
Placement resource providers, classes, traits). It creates nothing. Each call
is an atomic action in the report's Details tab. Rally's own read scenarios
(e.g. `NovaServers.list_servers`, `NovaHypervisors.*`,
`HeatStacks.list_stacks_and_resources`) are kept even where calls overlap:
they run as the environment's users rather than admin, and many do more than
list (show each item, search, data created by a context).

Not covered:

- Live/cold migration: needs two or more compute hosts; the current test cloud
  has one. Resize runs on one host only with Nova's `allow_resize_to_same_host`
  enabled.
- Services not deployed in the current test cloud: Designate, Ceilometer,
  Neutron BGPVPN, trunk extension, Neutron LBaaS.
- Aodh alarms: no Rally scenario in rally-openstack 4.1.0.
- Scenarios that leave resources behind in rally-openstack 4.1.0:
  `Octavia.*_pools`, `BarbicanOrders.create_key_and_delete`,
  `BarbicanContainers.create_and_add`.
- `NeutronNetworks.set_and_clear_router_gateway`: creates an external network.

The task file header lists the details. Every workload is listed in
[Appendix: Workloads](#appendix-workloads).

## Cleanup

Rally deletes the resources it created (names starting with `s_rally_` or
`c_rally_`). Cleanup failures are only logged as warnings and do not fail the
task, so check for leftovers after each run. `rally env cleanup` does not
help: for OpenStack it deletes nothing in rally-openstack 4.1.0.

`./bin/rally-task cleanup` (venv activated) runs rally-openstack's own
cleanup over every deployed service. It lists only, unless `--delete` is
given. A resource is selected when both hold:

- Its name has Rally's format (`s_rally_<8>_<8>`, `c_rally_<8>_<8>`).
- The first 8 characters (from the UUID of the workload that created it)
  match a run recorded in the Rally database. Each resource is printed with
  that task and workload.

`cleanup-force` skips the database check, for leftovers of runs the database
does not have (another or lost database, deleted tasks). It also selects any
resource named in Rally's format by hand, so check its list before adding
`--delete`. Unnamed resources (e.g. Keystone EC2 credentials), which Rally's
cleanup would delete, are always skipped.

```bash
./bin/rally-task cleanup                   # list leftovers (current env)
./bin/rally-task cleanup --delete          # delete them; run again to confirm
./bin/rally-task cleanup-force             # list, without the database check
./bin/rally-task cleanup-force --delete    # delete, without the database check
./bin/rally-task cleanup --env <name>      # another environment
```

Do not use `--delete` while a Rally task runs against the same cloud: the
resources it is using match too. Exit code 0 means nothing was found (or all
was deleted) and no errors were logged. Known causes
of leftovers are in [ToDo.md](ToDo.md).

## Notes

- Rally renders only task files with Jinja2. The environment spec and Heat
  templates are used as plain YAML.
- `VMTasks.dd_load_test` runs a script that needs `dc`, `top` and `free` in the
  guest image; it may fail on CirrOS.
- Quota workloads run in a temporary project, because their cleanup resets
  quotas to the defaults.

## Appendix: pre-commit

Not needed to run the tests. `.pre-commit-config.yaml` runs two hooks on
each commit; `pre-commit` is installed with the Setup step 1.

- [gitleaks](https://github.com/gitleaks/gitleaks): blocks secrets in the
  staged changes. `.gitleaks.toml` adds a rule for YAML `password` values,
  which the default rules miss.
- `forbid-credential-files`: blocks `env*.yaml`, `*.sqlite` and `rally.conf`.

Hooks check only tracked or staged files; untracked files are not checked.

```bash
pre-commit install          # once per clone, and again after recreating .venv
pre-commit run --all-files  # optional: first run downloads and builds the hook
```

## Appendix: Workloads

The 148 workloads of the default task arguments, in the order of the
report's Task overview. Category is the report's left menu; `-2` marks the
second workload of the same scenario. Load is iterations × concurrency.
`[F]` checks that a feature works; `[P]` measures duration. Workloads behind
a switch that is off by default (`enable_nova_aggregate_hosts`) are not
listed. The table is generated by `bin/gen-workload-table`; do not edit it
by hand.

After changing the task, update it (venv activated):

```bash
./bin/gen-workload-table --check   # compare only; exit 1 if outdated
./bin/gen-workload-table           # rewrite the table in both READMEs
```

- Type and objective come from each workload's `description` in the task,
  `"[F] English | Korean"` (or `[P]`); edit them there. A description in
  another format makes the script fail.
- It prints the workload and iteration counts; update [Load](#load) and
  [Coverage](#coverage) by hand if they differ.

<!-- workload-table:start -->
| Category / Scenario | Type | Load | Objective |
|---|---|---|---|
| Authenticate / keystone | `[P]` | 100×10 | Keystone token issue throughput |
| Authenticate / validate_<wbr>cinder | `[F]` | 2×1 | Cinder accepts a Keystone token |
| Authenticate / validate_<wbr>glance | `[F]` | 2×1 | Glance accepts a Keystone token |
| Authenticate / validate_<wbr>heat | `[F]` | 2×1 | Heat accepts a Keystone token |
| Authenticate / validate_<wbr>neutron | `[F]` | 2×1 | Neutron accepts a Keystone token |
| Authenticate / validate_<wbr>nova | `[F]` | 2×1 | Nova accepts a Keystone token |
| Authenticate / validate_<wbr>octavia | `[F]` | 2×1 | Octavia accepts a Keystone token |
| BarbicanContainers / create_<wbr>and_<wbr>delete | `[F]` | 2×1 | Generic container create/delete |
| BarbicanContainers / create_<wbr>certificate_<wbr>and_<wbr>delete | `[F]` | 2×1 | Certificate container create/delete |
| BarbicanContainers / create_<wbr>rsa_<wbr>and_<wbr>delete | `[F]` | 2×1 | RSA container create/delete |
| BarbicanContainers / list | `[F]` | 2×1 | List containers |
| BarbicanOrders / list | `[F]` | 2×1 | List orders |
| BarbicanSecrets / create_<wbr>and_<wbr>delete | `[P]` | 100×10 | Secret create/delete throughput |
| BarbicanSecrets / create_<wbr>and_<wbr>get | `[F]` | 2×1 | Secret create and get |
| BarbicanSecrets / create_<wbr>and_<wbr>list | `[F]` | 2×1 | Secret create and list |
| BarbicanSecrets / create_<wbr>symmetric_<wbr>and_<wbr>delete | `[F]` | 2×1 | Symmetric key secret create/delete |
| CinderQos / create_<wbr>and_<wbr>get_<wbr>qos | `[F]` | 2×1 | QoS spec create and get |
| CinderQos / create_<wbr>and_<wbr>set_<wbr>qos | `[F]` | 2×1 | QoS spec key update |
| CinderQos / create_<wbr>qos_<wbr>associate_<wbr>and_<wbr>disassociate_<wbr>type | `[F]` | 1×1 | QoS associate/disassociate with a volume type |
| CinderVolumeBackups / create_<wbr>incremental_<wbr>volume_<wbr>backup | `[F]` | 1×1 | Incremental backup (cinder-backup) |
| CinderVolumeTypes / create_<wbr>and_<wbr>delete_<wbr>volume_<wbr>type | `[F]` | 2×1 | Volume type create/delete |
| CinderVolumeTypes / create_<wbr>and_<wbr>set_<wbr>volume_<wbr>type_<wbr>keys | `[F]` | 2×1 | Volume type extra specs |
| CinderVolumeTypes / create_<wbr>and_<wbr>update_<wbr>encryption_<wbr>type | `[F]` | 1×1 | Encryption type update (LUKS) |
| CinderVolumeTypes / create_<wbr>volume_<wbr>type_<wbr>add_<wbr>and_<wbr>list_<wbr>type_<wbr>access | `[F]` | 2×1 | Private volume type access |
| CinderVolumeTypes / create_<wbr>volume_<wbr>type_<wbr>and_<wbr>encryption_<wbr>type | `[F]` | 2×1 | Encryption type create |
| CinderVolumes / create_<wbr>and_<wbr>accept_<wbr>transfer | `[F]` | 2×1 | Volume transfer create and accept |
| CinderVolumes / create_<wbr>and_<wbr>delete_<wbr>snapshot | `[F]` | 2×1 | Snapshot create/delete |
| CinderVolumes / create_<wbr>and_<wbr>delete_<wbr>volume | `[P]` | 20×4 | Empty volume create/delete time |
| CinderVolumes / create_<wbr>and_<wbr>delete_<wbr>volume-2 | `[P]` | 20×4 | Volume from image create/delete time |
| CinderVolumes / create_<wbr>and_<wbr>extend_<wbr>volume | `[F]` | 2×1 | Extend a volume |
| CinderVolumes / create_<wbr>and_<wbr>restore_<wbr>volume_<wbr>backup | `[F]` | 1×1 | Backup and restore (cinder-backup) |
| CinderVolumes / create_<wbr>and_<wbr>update_<wbr>volume | `[F]` | 2×1 | Update volume name and description |
| CinderVolumes / create_<wbr>and_<wbr>upload_<wbr>volume_<wbr>to_<wbr>image | `[F]` | 1×1 | Upload a volume to a Glance image |
| CinderVolumes / create_<wbr>volume_<wbr>and_<wbr>clone | `[F]` | 2×1 | Clone a volume |
| CinderVolumes / create_<wbr>volume_<wbr>and_<wbr>update_<wbr>readonly_<wbr>flag | `[F]` | 2×1 | Read-only flag |
| CinderVolumes / create_<wbr>volume_<wbr>from_<wbr>snapshot | `[F]` | 2×1 | Volume from a snapshot |
| CinderVolumes / modify_<wbr>volume_<wbr>metadata | `[F]` | 2×1 | Volume metadata set/delete |
| CustomCinderVolumes / create_<wbr>and_<wbr>attach_<wbr>volume | `[F]` | 1×1 | Attach a volume to a server |
| CustomCinderVolumes / create_<wbr>nested_<wbr>snapshots_<wbr>and_<wbr>attach_<wbr>volume | `[F]` | 1×1 | Nested snapshots attached to a server |
| CustomCinderVolumes / create_<wbr>snapshot_<wbr>and_<wbr>attach_<wbr>volume | `[F]` | 1×1 | Snapshot a volume and attach it |
| CustomNovaServers / boot_<wbr>and_<wbr>bounce_<wbr>server | `[F]` | 1×1 | Server stop/start, reboot, pause, suspend, lock, rescue, shelve |
| CustomNovaServers / boot_<wbr>server_<wbr>attach_<wbr>created_<wbr>volume_<wbr>and_<wbr>resize | `[F]` | 1×1 | Resize a server with an attached volume and confirm |
| CustomNovaServers / resize_<wbr>server | `[F]` | 1×1 | Resize a running server and confirm |
| CustomNovaServers / resize_<wbr>shutoff_<wbr>server | `[F]` | 1×1 | Resize a stopped server and confirm |
| GlanceImages / create_<wbr>and_<wbr>deactivate_<wbr>image | `[F]` | 1×1 | Image deactivate |
| GlanceImages / create_<wbr>and_<wbr>delete_<wbr>image | `[P]` | 20×4 | Image upload/delete time |
| GlanceImages / create_<wbr>and_<wbr>download_<wbr>image | `[F]` | 1×1 | Image download |
| GlanceImages / create_<wbr>and_<wbr>update_<wbr>image | `[F]` | 1×1 | Image upload and update |
| GlanceImages / create_<wbr>image_<wbr>and_<wbr>boot_<wbr>instances | `[F]` | 1×1 | Upload an image and boot two servers from it |
| GlanceImages / import_<wbr>and_<wbr>delete_<wbr>image | `[F]` | 1×1 | Interoperable image import (glance-direct) |
| GlanceImages / list_<wbr>images | `[P]` | 100×10 | List images throughput |
| Gnocchi / get_<wbr>status | `[F]` | 2×1 | Measurement processing status |
| Gnocchi / list_<wbr>capabilities | `[F]` | 2×1 | List aggregation methods |
| GnocchiArchivePolicy / create_<wbr>delete_<wbr>archive_<wbr>policy | `[F]` | 2×1 | Archive policy create/delete |
| GnocchiArchivePolicyRule / create_<wbr>delete_<wbr>archive_<wbr>policy_<wbr>rule | `[F]` | 2×1 | Archive policy rule create/delete |
| GnocchiMetric / create_<wbr>delete_<wbr>metric | `[P]` | 100×10 | Metric create/delete throughput |
| GnocchiResource / create_<wbr>delete_<wbr>resource | `[F]` | 2×1 | Resource create/delete |
| GnocchiResourceType / create_<wbr>delete_<wbr>resource_<wbr>type | `[F]` | 2×1 | Resource type create/delete |
| HeatStacks / create_<wbr>and_<wbr>delete_<wbr>stack | `[F]` | 1×1 | Stack with network, server and attached volume |
| HeatStacks / create_<wbr>and_<wbr>delete_<wbr>stack-2 | `[P]` | 20×4 | Stack create/delete time (no cloud resources) |
| HeatStacks / create_<wbr>and_<wbr>list_<wbr>stack | `[F]` | 2×1 | Stack create and list |
| HeatStacks / create_<wbr>check_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack check |
| HeatStacks / create_<wbr>snapshot_<wbr>restore_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack snapshot and restore |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>list_<wbr>output | `[F]` | 2×1 | List stack outputs |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>list_<wbr>output_<wbr>via_<wbr>API | `[F]` | 2×1 | List stack outputs (output API) |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>scale | `[F]` | 1×1 | Auto scaling: scale up via policy webhook |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>scale-2 | `[F]` | 1×1 | Auto scaling: scale down via policy webhook |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>show_<wbr>output | `[F]` | 2×1 | Show a stack output |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>show_<wbr>output_<wbr>via_<wbr>API | `[F]` | 2×1 | Show a stack output (output API) |
| HeatStacks / create_<wbr>suspend_<wbr>resume_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack suspend and resume |
| HeatStacks / create_<wbr>update_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack update |
| HeatStacks / list_<wbr>stacks_<wbr>and_<wbr>events | `[F]` | 2×1 | List events of stacks |
| HeatStacks / list_<wbr>stacks_<wbr>and_<wbr>resources | `[F]` | 2×1 | List resources of stacks |
| KeystoneBasic / add_<wbr>and_<wbr>remove_<wbr>user_<wbr>role | `[F]` | 2×1 | Role assignment add/remove |
| KeystoneBasic / authenticate_<wbr>user_<wbr>and_<wbr>validate_<wbr>token | `[P]` | 100×10 | Token issue and validate throughput |
| KeystoneBasic / create_<wbr>add_<wbr>and_<wbr>list_<wbr>user_<wbr>roles | `[F]` | 2×1 | Add roles to a user and list them |
| KeystoneBasic / create_<wbr>and_<wbr>delete_<wbr>ec2credential | `[F]` | 2×1 | EC2 credential create/delete |
| KeystoneBasic / create_<wbr>and_<wbr>delete_<wbr>role | `[F]` | 2×1 | Role create/delete |
| KeystoneBasic / create_<wbr>and_<wbr>delete_<wbr>service | `[F]` | 2×1 | Service catalog entry create/delete |
| KeystoneBasic / create_<wbr>and_<wbr>list_<wbr>users | `[F]` | 2×1 | User create and list |
| KeystoneBasic / create_<wbr>and_<wbr>update_<wbr>user | `[F]` | 2×1 | User update |
| KeystoneBasic / create_<wbr>update_<wbr>and_<wbr>delete_<wbr>tenant | `[F]` | 2×1 | Project create/update/delete |
| KeystoneBasic / create_<wbr>user_<wbr>set_<wbr>enabled_<wbr>and_<wbr>delete | `[F]` | 2×1 | User enable/disable |
| KeystoneBasic / create_<wbr>user_<wbr>update_<wbr>password | `[F]` | 2×1 | User password change |
| KeystoneBasic / get_<wbr>entities | `[F]` | 2×1 | Get project, user, role and service by ID |
| NeutronNetworks / associate_<wbr>and_<wbr>dissociate_<wbr>floating_<wbr>ips | `[F]` | 2×1 | Floating IP associate/dissociate |
| NeutronNetworks / create_<wbr>and_<wbr>bind_<wbr>ports | `[F]` | 2×1 | Bind ports to an agent host |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>floating_<wbr>ips | `[P]` | 20×4 | Floating IP create/delete time |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>networks | `[P]` | 20×4 | Network create/delete time |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>ports | `[P]` | 20×4 | Port create/delete time |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>routers | `[P]` | 20×2 | Router create/delete time |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>networks | `[F]` | 2×1 | Network update |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>ports | `[F]` | 2×1 | Port update |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>routers | `[F]` | 2×1 | Router update |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>subnets | `[F]` | 2×1 | Subnet update |
| NeutronNetworks / list_<wbr>agents | `[F]` | 2×1 | List agents |
| NeutronSecurityGroup / create_<wbr>and_<wbr>delete_<wbr>security_<wbr>group_<wbr>rule | `[F]` | 2×1 | Security group rule create/delete |
| NeutronSecurityGroup / create_<wbr>and_<wbr>update_<wbr>security_<wbr>groups | `[F]` | 2×1 | Security group update |
| NovaAggregates / create_<wbr>and_<wbr>delete_<wbr>aggregate | `[F]` | 2×1 | Aggregate create/delete |
| NovaAvailabilityZones / list_<wbr>availability_<wbr>zones | `[F]` | 2×1 | List availability zones |
| NovaFlavors / create_<wbr>and_<wbr>delete_<wbr>flavor | `[F]` | 2×1 | Flavor create/delete |
| NovaFlavors / create_<wbr>flavor_<wbr>and_<wbr>add_<wbr>tenant_<wbr>access | `[F]` | 2×1 | Private flavor access |
| NovaFlavors / create_<wbr>flavor_<wbr>and_<wbr>set_<wbr>keys | `[F]` | 2×1 | Flavor extra specs |
| NovaHypervisors / list_<wbr>and_<wbr>get_<wbr>hypervisors | `[F]` | 2×1 | List hypervisors and show each |
| NovaHypervisors / list_<wbr>and_<wbr>get_<wbr>uptime_<wbr>hypervisors | `[F]` | 2×1 | Hypervisor uptime |
| NovaHypervisors / list_<wbr>and_<wbr>search_<wbr>hypervisors | `[F]` | 2×1 | Search hypervisors by host name |
| NovaHypervisors / statistics_<wbr>hypervisors | `[F]` | 2×1 | Hypervisor statistics |
| NovaKeypair / boot_<wbr>and_<wbr>delete_<wbr>server_<wbr>with_<wbr>keypair | `[F]` | 1×1 | Boot a server with a keypair |
| NovaKeypair / create_<wbr>and_<wbr>delete_<wbr>keypair | `[F]` | 2×1 | Keypair create/delete |
| NovaServerGroups / create_<wbr>and_<wbr>delete_<wbr>server_<wbr>group | `[F]` | 2×1 | Server group create/delete |
| NovaServers / boot_<wbr>and_<wbr>delete_<wbr>multiple_<wbr>servers | `[P]` | 5×1 | Boot several servers in one request |
| NovaServers / boot_<wbr>and_<wbr>delete_<wbr>server | `[P]` | 20×4 | Server boot/delete time (image-backed) |
| NovaServers / boot_<wbr>and_<wbr>get_<wbr>console_<wbr>output | `[F]` | 1×1 | Server console output |
| NovaServers / boot_<wbr>and_<wbr>get_<wbr>console_<wbr>url | `[F]` | 1×1 | noVNC console URL |
| NovaServers / boot_<wbr>and_<wbr>rebuild_<wbr>server | `[F]` | 1×1 | Rebuild a server |
| NovaServers / boot_<wbr>and_<wbr>update_<wbr>server | `[F]` | 1×1 | Update server name and description |
| NovaServers / boot_<wbr>server_<wbr>and_<wbr>attach_<wbr>interface | `[F]` | 1×1 | Hot-plug a network interface |
| NovaServers / boot_<wbr>server_<wbr>associate_<wbr>and_<wbr>dissociate_<wbr>floating_<wbr>ip | `[F]` | 1×1 | Floating IP associate/dissociate on a server |
| NovaServers / boot_<wbr>server_<wbr>attach_<wbr>created_<wbr>volume_<wbr>and_<wbr>extend | `[F]` | 1×1 | Extend a volume attached to a running server |
| NovaServers / boot_<wbr>server_<wbr>attach_<wbr>volume_<wbr>and_<wbr>list_<wbr>attachments | `[F]` | 1×1 | Attach two volumes and list attachments |
| NovaServers / boot_<wbr>server_<wbr>from_<wbr>volume_<wbr>and_<wbr>delete | `[P]` | 15×4 | Server boot/delete time (volume-backed) |
| NovaServers / boot_<wbr>server_<wbr>from_<wbr>volume_<wbr>and_<wbr>resize | `[F]` | 1×1 | Resize a volume-backed server and confirm |
| NovaServers / boot_<wbr>server_<wbr>from_<wbr>volume_<wbr>snapshot | `[F]` | 1×1 | Boot from a volume snapshot |
| NovaServers / list_<wbr>servers | `[P]` | 100×10 | List servers throughput |
| NovaServers / snapshot_<wbr>server | `[F]` | 1×1 | Snapshot a server and boot from it |
| NovaServices / list_<wbr>services | `[F]` | 2×1 | List compute services |
| Octavia / create_<wbr>and_<wbr>delete_<wbr>loadbalancers | `[P]` | 2×1 | Load balancer provisioning time |
| Octavia / create_<wbr>and_<wbr>stats_<wbr>loadbalancers | `[F]` | 1×1 | Load balancer (amphora) create and stats |
| Octavia / create_<wbr>and_<wbr>update_<wbr>loadbalancers | `[F]` | 1×1 | Load balancer update (leaves resources, see ToDo) |
| Quotas / cinder_<wbr>get | `[F]` | 2×1 | Get Cinder quotas |
| Quotas / cinder_<wbr>update | `[F]` | 2×1 | Update Cinder quotas |
| Quotas / cinder_<wbr>update_<wbr>and_<wbr>delete | `[F]` | 2×1 | Update and reset Cinder quotas |
| Quotas / neutron_<wbr>update | `[F]` | 2×1 | Update Neutron quotas |
| Quotas / nova_<wbr>get | `[F]` | 2×1 | Get Nova quotas |
| Quotas / nova_<wbr>update | `[F]` | 2×1 | Update Nova quotas |
| Quotas / nova_<wbr>update_<wbr>and_<wbr>delete | `[F]` | 2×1 | Update and reset Nova quotas |
| ReadOnlyAPI / barbican | `[P]` | 100×10 | Read API load: secrets, containers, orders |
| ReadOnlyAPI / cinder | `[P]` | 100×10 | Read API load: volumes, snapshots, backups, types, QoS, services, zones |
| ReadOnlyAPI / glance | `[P]` | 100×10 | Read API load: images, stores |
| ReadOnlyAPI / gnocchi | `[P]` | 100×10 | Read API load: metrics, resources, types, policies, rules, status |
| ReadOnlyAPI / heat | `[P]` | 100×10 | Read API load: stacks, resource types, template versions, services |
| ReadOnlyAPI / keystone | `[P]` | 100×10 | Read API load: projects, users, roles, services, endpoints |
| ReadOnlyAPI / neutron | `[P]` | 100×10 | Read API load: networks, subnets, ports, routers, floating IPs, security groups and rules, agents, extensions |
| ReadOnlyAPI / nova | `[P]` | 100×10 | Read API load: servers, flavors, keypairs, server groups, zones, hypervisors, services, aggregates |
| ReadOnlyAPI / octavia | `[P]` | 100×10 | Read API load: load balancers, listeners, pools, health monitors, amphorae, providers, flavors |
| ReadOnlyAPI / placement | `[P]` | 100×10 | Read API load: resource providers, resource classes, traits |
| VMTasks / boot_<wbr>runcommand_<wbr>delete | `[F]` | 2×1 | Boot, floating IP, SSH, metadata service, delete |
| VMTasks / dd_<wbr>load_<wbr>test | `[P]` | 2×1 | dd write/read load inside the guest |
<!-- workload-table:end -->
