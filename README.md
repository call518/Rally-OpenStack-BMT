# Rally-OpenStack-BMT

A single [Rally](https://rally.readthedocs.io/) task that runs functional and
performance tests against every OpenStack service of a cloud. It is developed
and run against a Kolla-Ansible cloud (environment `OpenStack-Kolla-Single`).

## Files

| Path | Purpose |
|---|---|
| `kolla-single-full.yaml.jinja` | The task (Rally task format v2, Jinja2 template) |
| `templates/heat/` | Heat templates used by the Heat workloads |
| `plugins/` | Custom Rally scenarios for the read-only API load (`ReadOnlyAPI.*`) |
| `scripts/rally-task` | Optional convenience wrapper (see [rally-task](#rally-task-optional)) |
| `scripts/rally-cleanup` | Finds and deletes resources left behind by Rally runs (see [Cleanup](#cleanup)) |
| `ToDo.md`, `ToDo.ko.md` | Open issues of the task |
| `env.yaml.template` | Sample Rally environment spec |
| `rally.conf.template` | Sample Rally configuration (database location) |
| `img/` | Report screenshots used in this README |

`env.yaml` (credentials), `rally.sqlite` and `index.html` are
git-ignored. Additional environment specs named `env*.yaml` (e.g.
`env.prod.yaml`) are git-ignored too.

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
```

## Usage

Run from the repository root with the venv activated: Heat template and plugin
paths are relative to the current directory.

```bash
rally --plugin-paths plugins task validate kolla-single-full.yaml.jinja
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja
rally task report --out kolla-single-full.html    # report of the last task
scripts/rally-cleanup                             # check for leftovers
```

`scripts/rally-cleanup` lists resources the run left behind; see
[Cleanup](#cleanup) before deleting them with `--delete`.

`--plugin-paths plugins` loads the custom scenarios in `plugins/` (the
environment variable `RALLY_PLUGIN_PATHS=plugins` does the same). Without it,
validation fails with "There is no Scenario plugin `ReadOnlyAPI.keystone`";
to run without the plugins, pass `--task-args '{"enable_api_read": false}'`.

`rally task start` exits with 0 on success and 2 on an SLA failure.
`rally task report` without a UUID uses the last started task; for another
one, run `rally task report <task-uuid> --out <file>` (`rally task list`
shows the UUIDs).

### rally-task (optional)

`scripts/rally-task` is a local convenience wrapper, not part of Rally. It
passes its arguments to `rally task` and, after `start`/`restart`, writes the
HTML report to a web root (default `/var/www/html`, override with
`RALLY_TASK_WEB_ROOT`) as `<task file name without extensions>.html` and links
`index.html` to it. It adds this repository's `plugins/` to
`RALLY_PLUGIN_PATHS`, so `--plugin-paths` is not needed. It refuses a task file
given without a command. Use it or not as you prefer; `rally-task --help`
describes it.

```bash
sudo ln -s "$PWD/scripts/rally-task" /usr/local/bin/rally-task
rally-task start kolla-single-full.yaml.jinja    # → /var/www/html/kolla-single-full.html
```

### Task arguments

Pass with `--task-args '{"name": value, ...}'`.

| Argument | Default | Meaning |
|---|---|---|
| `image_name` | `cirros-0.6.3-x86_64` | Image for servers |
| `flavor_name` | `m1.tiny` | Flavor for servers |
| `image_username` | `cirros` | SSH user of the image |
| `floating_network` | `public-external-net` | External network |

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
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja --task-args '{"enable_heat": false, "enable_octavia": false}'
```

## Load

The defaults are a light load sized for a small test cloud: about 2,000
iterations in total, at most 10 concurrent API requests, and at most 4
resources of one kind alive at a time. `times` is the number of iterations of
a workload; `concurrency` is how many iterations run at once.

| Group | Arguments (default) | Workloads | Load per workload |
|---|---|---|---|
| Functional `[F]` | `func_times` (2) | 85 workloads (30 more fixed at 1) | `func_times` iterations, 1 at a time |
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
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja --task-args '{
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

144 workloads by default: Keystone, Nova, Cinder, Neutron, Glance, Heat,
Octavia, Barbican, Gnocchi, quotas, and the VM data plane (boot, floating IP,
SSH, metadata, dd load). `[F]` workloads check that features work; `[P]`
workloads measure duration. Every workload has the SLA `failure_rate: max 0`.

The read-only API load (`ReadOnlyAPI.*` in `plugins/readonly_api.py`) adds
what rally-openstack lacks: for each service, one iteration calls its
list/show APIs as admin (e.g. Neutron networks, ports, routers, agents;
Placement resource providers, classes, traits). It creates nothing. Each call
is an atomic action in the report's Details tab.

Not covered:

- Live/cold migration and resize: need two or more compute hosts; the current
  test cloud has one.
- Services not deployed in the current test cloud: Designate, Ceilometer,
  Neutron BGPVPN, trunk extension, Neutron LBaaS.
- Aodh alarms: no Rally scenario in rally-openstack 4.1.0.
- Scenarios that leave resources behind in rally-openstack 4.1.0:
  `Octavia.*_pools`, `BarbicanOrders.create_key_and_delete`,
  `BarbicanContainers.create_and_add`.
- `NeutronNetworks.set_and_clear_router_gateway`: creates an external network.

The task file header lists the details.

## Cleanup

Rally deletes the resources it created (names starting with `s_rally_` or
`c_rally_`). Cleanup failures are only logged as warnings and do not fail the
task, so check for leftovers after each run. `rally env cleanup` does not
help: for OpenStack it deletes nothing in rally-openstack 4.1.0.

`scripts/rally-cleanup` (venv activated) runs rally-openstack's own cleanup
over every deployed service. It lists only, unless `--delete` is given. A
resource is selected when both hold:

- Its name has Rally's format (`s_rally_<8>_<8>`, `c_rally_<8>_<8>`).
- The first 8 characters (from the UUID of the workload that created it)
  match a run recorded in the Rally database. Each resource is printed with
  that task and workload.

`--any-run` skips the database check, for leftovers of runs the database
does not have (another or lost database, deleted tasks). It also selects any
resource named in Rally's format by hand, so check the list before adding
`--delete`. Unnamed resources (e.g. Keystone EC2 credentials), which Rally's
cleanup would delete, are always skipped.

```bash
scripts/rally-cleanup                    # list leftovers (current env)
scripts/rally-cleanup --delete           # delete them; run again to confirm
scripts/rally-cleanup --any-run          # list, without the database check
scripts/rally-cleanup --env <name>       # another environment
```

To run it as `rally-cleanup` from any directory (optional, like
`rally-task`; the venv must still be activated):

```bash
sudo ln -s "$PWD/scripts/rally-cleanup" /usr/local/bin/rally-cleanup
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
