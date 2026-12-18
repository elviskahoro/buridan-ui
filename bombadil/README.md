# Bombadil

[Bombadil](https://github.com/antithesishq/bombadil) explores the `/bombadil`
fixtures page and checks the properties in `specification.ts`.

## What the spec uses

- **Properties:** invariants (`counterInRange`, `maxNotifications`), guarantees
  (`errorClearsOnSuccess`), liveness (`loadingEnds`, `dataAppearsAfterLoading`,
  via `eventually().within()`), and the `noResourceLeak` extra (DOM growth).
  Default `noHttpErrorCodes` / `noUnhandledPromiseRejections` stay on;
  `noUncaughtExceptions` / `noConsoleErrors` are re-implemented to ignore only
  Reflex's known SSR hydration messages (`KNOWN_NOISE`).
- **Actions:** `weighted()` mix of default clicks/inputs/scroll plus custom
  actions (`fillName`, `notifyBurst`) that reach deep states quickly.
- **Bug injection:** `?bug=counter|notifications|form|leak` breaks one fixture.
  CI requires Bombadil to catch every one, so a spec that loses its teeth fails.
  Each bug run retries up to `ATTEMPTS` (default 3) fresh random explorations
  rather than replaying committed traces (which rot on any fixture/spec edit),
  so a rare unlucky miss does not turn CI red.
- **Shrinking/reproducing:** with `SHRINK=1` (set for every bug task in CI) `run.sh`
  first checks the violation replays, then shrinks the trace, each capped at
  `SHRINK_TIMEOUT` (default 5m) and never failing the job. `shrink` is
  experimental and depends on replay; flaky replay (websocket timing, real-time
  delays) makes it stall, which is why the replay check logs a warning;
  reproduce with `bombadil browser test --reproduce=<trace> <url> bombadil/specification.ts`.

## Run

All logic is Dagger/Python (`ci/main.py bombadil`, `ci/bombadil_job.py`); no shell scripts.
Dagger needs Docker, so run it on RWX:

```bash
rwx run .rwx/bombadil.yml --wait --access-token "$RWX_ACCESS_TOKEN_ELVISKAHORO"
```

Locally with Docker: `ci/run.sh bombadil healthy` (or `counter|notifications|form|leak`).
Traces land in `ci-out/bombadil-output`; inspect with `bombadil browser inspect <dir>`.
Env: `TIME_LIMIT` (default 2m), `ATTEMPTS` (bug modes, default 3), `SHRINK=1`.
Chrome, Bombadil and bun are sha256-pinned in `ci/main.py`; bump version and hash together.
