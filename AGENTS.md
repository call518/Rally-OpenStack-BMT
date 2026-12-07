# AGENTS.md

Guidelines for AI agents working in this repository. See README.md for what
the repository contains and how it is used.

## Purpose

- `kolla-single-full.yaml.jinja.template` is the single task that tests
  every OpenStack feature the target cloud can run, functional and
  performance, in one run. Keep it as one task; do not split it into several
  task files. Only files Rally requires to be separate (e.g. Heat templates)
  live elsewhere.
- Users copy the template to `kolla-single-full.yaml.jinja` (git-ignored)
  and run the copy; it is the file their runs use, and it may hold their own
  values (image, flavor, sizes). Docs and examples run the copy.
- Which file to change:
  - A problem in or a change to the user's run (values, sizes, a failure
    caused by their image or cloud): change the copy, keeping the user's
    other values. Do not touch the template.
  - A change every user needs (scenarios, a fix to how the task uses
    Rally, the repository's defaults): change the template and, if the
    copy exists, apply the same edit to the copy in the same step, without
    asking. Edit only the affected lines and keep the user's own values;
    never replace the copy with the template. Validate both files.
  - If it is unclear which one is meant, ask before editing.
- The task is not limited to single-node clouds. Limits of the current test
  cloud (e.g. one compute host) are facts about that environment, not design
  goals; describe them as such.
- Coverage is "everything possible". When excluding a scenario, state the
  reason in the task file header (not deployed, single host, leaves
  resources behind, touches shared infrastructure).

## Safety

- After a run the cloud must be back in its pre-test state. Do not add
  scenarios that leave resources behind or change shared infrastructure;
  if one is needed, put it behind a switch that is off by default.
- Never commit or print credentials. `env.yaml` and
  `rally.sqlite` hold credentials and stay git-ignored; use the `.template`
  files for samples.
- Ask before any action that changes the cloud outside a Rally run (e.g.
  deleting leftovers) and before editing files outside this repository
  (e.g. `~/.rally/rally.conf`). `scripts/rally-cleanup` only lists by default;
  running it with `--delete` is such an action.
- Record known open issues (e.g. a scenario that leaves resources behind) in
  `ToDo.md` and `ToDo.ko.md`, kept equivalent.

## Implementation

- Check behavior against the versions installed in `.venv` (currently
  rally-openstack 4.1.0 and rally 5.2.0), not other versions or memory. When
  they change, re-check the version notes in the READMEs and the task header.
- Validate every task change with
  `rally --plugin-paths plugins task validate <changed file>` (the template,
  the copy, or both) before reporting it done. Validation does not prove a run succeeds; say what was not run.
- Task arguments: use `x or default` for values and `x | default(...)` for
  booleans, so that an explicit `false` is kept.
- `scripts/rally-task`: `start`/`restart` must always be explicit. Commands
  are case-sensitive (lowercase only); file names and extensions are
  case-insensitive.
- Custom scenarios live in `plugins/` and only where rally-openstack has
  none (currently read-only API load). They must create nothing, or clean up
  everything they create. They add to Rally's own scenarios and never
  replace them, even where calls overlap.
- Finish what you start: handle the full case, not a partial one.

## Language and docs

- Write all documentation and examples with the official `rally` commands
  (`rally task start ...`). `scripts/rally-task` is only a local convenience
  wrapper (runs `rally task` and writes the HTML and JSON reports named after
  the task file and time); mention it briefly as optional, never as the way to run the task.
- English for code, comments, script messages and help text. Exception: the
  comments in `.pre-commit-config.yaml` are in Korean.
- Keep README.md (English) and README.ko.md (Korean) equivalent; update both
  together.
- The workload appendix of both READMEs is generated; never edit the table
  between the `workload-table` markers by hand. After any change to the task
  (workloads, descriptions, default arguments, switches):
  1. Run `scripts/gen-workload-table --check` (venv activated).
  2. If it names missing or unused objectives, edit `OBJECTIVES` in the
     script: add English and Korean text for new workloads, remove entries of
     removed ones. Keys are (scenario, n-th workload of that scenario in the
     task), so inserting a workload before another of the same scenario
     shifts the keys after it.
  3. Run `scripts/gen-workload-table` to update both READMEs, then `--check`
     again; it must print "up to date".
  4. Compare the counts it prints (workloads, iterations, [F]/[P]) with Load
     and Coverage in both READMEs and update those by hand.
- Keep docs short and clear.
