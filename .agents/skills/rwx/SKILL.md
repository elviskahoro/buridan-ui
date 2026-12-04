---
name: rwx
metadata:
  version: "0.2.0"
description: >-
  Used to create, modify, or understand an RWX CI/CD config or any other file in
  a `.rwx` directory. TRIGGER when: the user asks about RWX; wants to create or
  modify an RWX config; says things like "CI failed", "CI is red", or "tests are
  failing in CI"; asks "what's failing on my PR / branch / commit?"; wants to 
  run tests or build steps in a sandbox; wants to debug test failures, check a 
  run status, fetch logs/artifacts, or start a run loop.
argument-hint: [optional description, e.g. "CI pipeline with tests and deploy"]
allowed-tools:
  Bash(rwx lint *), Bash(rwx docs *), Bash(rwx logs *), Bash(rwx artifacts *),
  Bash(rwx results *), Bash(rwx whoami), Bash(rwx * --help)
---

# Using RWX

Ensure the user is signed in and on the latest version of the RWX CLI before
getting started: `rwx whoami`

## RWX Run Definition Syntax

When working with RWX, it is extremely important to use the reference
documentation. Run the following command to pull the reference documentation.
The output is already constrained in size, and it is very important to not
truncate the output of this command.

`rwx docs pull /migrating/rwx-reference`

If you encounter a question not covered by these references, use
`rwx docs search "<query>"` to find the relevant documentation page, then
`rwx docs pull` the result.

## Executing Runs

If the user chooses, you can kick off an actual run on RWX:

`rwx run .rwx/<file>.yml --wait`

When the run finishes, results will be shown, and you can iterate until the run
passes.

You do not need to commit or push to invoke a run with RWX, even if the run
definition references a commit sha. RWX will automatically patch the git clone
with the local contents.

## Check CI / run results or status of a branch

If you have been asked to check on run failures or CI failures, or if you have
been asked to check the current run status of the current branch or a given
branch:

`rwx results -h`

## Sandboxes

If the user mentions using a sandbox:

`rwx sandbox exec -- <command>`

## Generate or Modify RWX Config

You may have been tasked with creating, modifying, or understanding/explaining
an RWX CI/CD config for this project. Use the same aforementioned documentation.

When making changes, you can run validation on the config:

    rwx lint .rwx/<name>.yml

## Repo-specific notes (buridan-ui)

CI definitions live in `.rwx/` (`tests.yml`, `trunk-check.yml`, `validate-assets.yml`, `trunk-impacted-targets.yml`, `pyright.yml`, `pyrefly.yml`). Each has an `on.cli` trigger, so it can be started locally.

### Auth: injected tokens, one per RWX workspace

Env vars named `RWX_ACCESS_TOKEN_<SUFFIX>` or `RWC_ACCESS_TOKEN_<SUFFIX>` are injected into the environment. Each token is scoped to one RWX workspace. List the names without values:

    env | grep -E '^RW[XC]_ACCESS_TOKEN_' | cut -d= -f1

The `<SUFFIX>` is the workspace name, uppercased. The prefix may be `RWC_` instead of `RWX_` (e.g. `RWC_ACCESS_TOKEN_ELVISKAHORO`); match on the suffix. The token for this repo is the one whose suffix matches the repo owner (the owner in the `git remote` URL, e.g. `github.com/<owner>/buridan-ui`, uppercased). Use the other token only for runs in the other workspace.

The CLI reads only `RWX_ACCESS_TOKEN` (or `--access-token`), so export the matching token under that name. Do this per command and never print the token:

    OWNER=$(git remote get-url origin | sed -E 's#.*[:/]([^/]+)/[^/]+(\.git)?$#\1#' | tr a-z A-Z)
    export RWX_ACCESS_TOKEN="$(printenv "RWX_ACCESS_TOKEN_$OWNER" || printenv "RWC_ACCESS_TOKEN_$OWNER")"

    # or, one-off:
    rwx runs list --access-token "$RWX_ACCESS_TOKEN"

A run, task, or log ID only resolves under the workspace that owns it. If a lookup returns not-found or unauthorized, switch tokens.

### Running a pipeline with your current git changes

`rwx run` sends a git patch with the run, so no commit or push is needed:

- Base: the closest ancestor of local `HEAD` that is already on `origin`. `event.git.sha` resolves to it.
- Patch on top: unpushed local commits, staged changes, unstaged changes, and untracked files.
- Excluded: anything in `.gitignore`. Git LFS changes error out; commit and push those first.
- `RWX_DISABLE_GIT_PATCH=1` turns patching off.

    rwx run .rwx/tests.yml --wait --fail-fast          # run CI on the working tree, wait for result
    rwx run .rwx/tests.yml --target <task-key> --wait  # only one task (and its dependencies)

    rwx run .rwx/tests.yml --title "wip: my change" --json

The `git/clone` task takes `ref: ${{ init.commit-sha }}`, and the `cli` trigger sets `commit-sha: ${{ event.git.sha }}`. That wiring is what makes the patch apply, so keep it when editing `.rwx/*.yml`. Edits to the `.rwx` files themselves are also picked up locally.

### Type checking without a local `.venv`

`pyright.yml` and `pyrefly.yml` run the checkers with a synced venv on your working tree (uncommitted, untracked and unpushed commits included). Use them instead of retrying locally when there is no `.venv` or memory is tight. They are manual only: no PR or push trigger.

    rwx run .rwx/pyright.yml --wait                                  # whole project
    rwx run .rwx/pyright.yml --wait --init paths="app/foo.py app/bar.py"   # specific files

    rwx run .rwx/pyrefly.yml --wait --init paths="app/foo.py"

A failed run prints the failing task id; read the errors with `rwx logs <task-id>`.

### Logs and results

    rwx runs list
    rwx results <run-id>                          # status and failures for a run

    rwx logs <task-id>                            # download logs for a task
    rwx logs <run-id> --task <task-key> --output /tmp/logs

`rwx run` prints the run URL and ID. Use `--json` for parsing.

### Docs

`rwx docs search "<query>"` and `rwx docs pull /docs/cli-triggers` (also `/docs/cli-reference/rwx-run`).

### Sandbox

All execution (tests, builds, type checks) runs in an RWX sandbox or `rwx run`, never locally. Config: `.rwx/sandbox.yml`. Use `rwx sandbox exec -- <cmd>` (add `--access-token` per the auth section above).
