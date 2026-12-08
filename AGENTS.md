# AGENTS.md

This file sets broad direction only. Do not add specific, rigid rules
(formats, file details, exact procedures) to it.

## Purpose

- One Rally task tests everything the target cloud can run, functional and
  performance, in one run. Keep it as one task; when a scenario is excluded,
  state why in the task header.
- The template is the shared task; users run their own copies of it in
  tasks/. Apply every fix and update of the template to all copies: they
  keep the template's form, with each copy's own values kept. Fix what only
  concerns one run in that copy only.
- Limits of the current test cloud are facts about that environment, not
  design goals.

## Safety

- After a run the cloud must be back in its pre-test state. Anything that
  leaves resources behind or touches shared infrastructure stays off by
  default.
- Never commit or print credentials.
- Ask before changing the cloud outside a Rally run (e.g. deleting
  leftovers) or files outside this repository.

## Implementation

- Verify behavior against the installed versions, not memory.
- Validate every task change and say what was not run.
- Prefer Rally's own scenarios; add custom plugins only where none exist,
  and they must clean up after themselves.
- Keep tools simple and consistent; finish what you start.

## Docs

- Code, comments and help text in English by default, unless the user
  says otherwise. Commit messages in English only, without a translation.
- Keep README.md and README.ko.md equivalent, short and correct; the
  workload appendix is generated, not edited by hand.
