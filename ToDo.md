# ToDo

Open issues of the task. Korean version: [ToDo.ko.md](ToDo.ko.md).

## Octavia.create_and_update_loadbalancers leaves resources behind

Found after the run of 2026-12-06 (task `f2a710a5`, workload `eb5782b8`):
load balancer `s_rally_eb5782b8_*` (with its amphora) and the context network
and subnet `c_rally_eb5782b8_*` were left. The task and its SLA still passed.

Cause (rally-openstack 4.1.0):

1. The scenario renames the load balancer (`load_balancer_set`) and ends
   without waiting; Octavia keeps it in `PENDING_UPDATE` for a few seconds.
2. Cleanup deletes it right away and gets 409. It retries 3 times without a
   pause and ignores only 409 `PENDING_DELETE`, so it gives up with a warning.
3. The load balancer's VIP port keeps the network in use, so the network
   context cannot delete the network and subnet either.

Options (not decided):

- Disable the workload and list it under "Not covered" in the task header.
- Replace it with a custom scenario that waits after the update and deletes
  the load balancer (more plugin code to maintain).

Until then, remove leftovers with `./bin/rally-task cleanup --delete` (see README,
Cleanup).
