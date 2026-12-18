"""Runs INSIDE the Dagger container: serve the exported site, then run Bombadil.

Usage: python ci/bombadil_job.py <healthy|counter|notifications|form|leak>
Env: TIME_LIMIT (default 2m), ATTEMPTS (bug modes, default 3), SHRINK=1,
SHRINK_TIMEOUT (default 5m), OUT (default bombadil-output).
"""

# Reason: runs inside the CI container; commands are fixed, not untrusted input.

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ORIGIN = "http://localhost:3000"
SRV = Path("/srv")
SPEC = "bombadil/specification.ts"
API_PATCH = (
    'const o=location.origin,w=o.replace(/^http/,"ws");'
    'var e={PING:o+"/ping",EVENT:w+"/_event",UPLOAD:o+"/_upload",'
    'AUTH_CODESPACE:o+"/auth-codespace",HEALTH:o+"/_health",'
    'ALL_ROUTES:o+"/_all_routes",TRANSPORT:"websocket",TEST_MODE:!1};export{e as t};'
)
FLAGS = ["--headless", "--no-sandbox"]


def export_frontend() -> None:
    """Export the static frontend into /srv and point its API URL at the page origin."""
    env = {**os.environ, "REFLEX_ENV": "prod"}
    subprocess.run(["uv", "run", "reflex", "init"], check=True, env=env)
    subprocess.run(
        ["uv", "run", "reflex", "export", "--frontend-only"],
        check=True,
        env=env,
    )
    subprocess.run(["unzip", "-qo", "frontend.zip", "-d", str(SRV)], check=True)
    Path("frontend.zip").unlink()
    for f in (SRV / "assets").rglob("*"):
        if f.is_file() and "localhost:8000" in f.read_text(errors="ignore"):
            f.write_text(API_PATCH)
            return
    sys.exit("no asset contains localhost:8000; Reflex export layout changed")


def serve() -> None:
    """Start the Reflex backend and Caddy, wait until /bombadil/ answers."""
    env = {**os.environ, "PORT": "3000", "REFLEX_ENV": "prod"}
    subprocess.Popen(
        [
            ".venv/bin/reflex",
            "run",
            "--env",
            "prod",
            "--backend-only",
            "--backend-port",
            "8000",
        ],
        env=env,
        stdout=Path("reflex.log").open("w"),  # noqa: SIM115
        stderr=subprocess.STDOUT,
    )
    subprocess.Popen(
        ["caddy", "run", "--config", "Caddyfile", "--adapter", "caddyfile"],
        env=env,
        stdout=Path("caddy.log").open("w"),  # noqa: SIM115
        stderr=subprocess.STDOUT,
    )
    for _ in range(120):
        try:
            urllib.request.urlopen(f"{ORIGIN}/bombadil/", timeout=2)
        except OSError:
            time.sleep(2)
        else:
            return
    for log in ("reflex.log", "caddy.log"):
        print(Path(log).read_text(), file=sys.stderr)
    sys.exit("site did not come up")


def bombadil(*args: str, timeout: str | None = None) -> int:
    cmd = ["bombadil", "browser", *args]
    if timeout:
        cmd = ["timeout", "-k", "15s", timeout, *cmd]
    return subprocess.run(cmd, check=False).returncode


def run_healthy(out: Path, limit: str) -> int:
    return bombadil(
        "test", *FLAGS, f"--output-path={out}/healthy", "--output-path-overwrite",
        f"--time-limit={limit}", f"{ORIGIN}/bombadil/", SPEC,
    )  # fmt: skip


def run_bug(mode: str, out: Path, limit: str) -> int:
    """The injected bug MUST be caught (non-zero exit); retry fresh explorations."""
    url = f"{ORIGIN}/bombadil/?bug={mode}"
    attempts = int(os.environ.get("ATTEMPTS", "3"))
    rc = 0
    for i in range(1, attempts + 1):
        rc = bombadil(
            "test", *FLAGS, f"--output-path={out}/{mode}", "--output-path-overwrite",
            "--exit-on-violation", f"--time-limit={limit}", url, SPEC,
        )  # fmt: skip
        if rc != 0:
            break
        print(
            f"attempt {i}/{attempts}: injected '{mode}' bug not caught",
            file=sys.stderr,
        )
    if rc == 0:
        print(
            f"Bombadil missed the injected '{mode}' bug in {attempts} attempts",
            file=sys.stderr,
        )
        return 1
    print(f"caught injected '{mode}' bug (exit {rc})")
    if os.environ.get("SHRINK") == "1":
        shrink(mode, out, url)
    return 0


def shrink(mode: str, out: Path, url: str) -> None:
    """Best-effort: replay then shrink the trace; never fails the job."""
    cap = os.environ.get("SHRINK_TIMEOUT", "5m")
    replay = bombadil(
        "test", *FLAGS, f"--reproduce={out}/{mode}", f"--output-path={out}/{mode}-replay",
        "--output-path-overwrite", "--exit-on-violation", url, SPEC, timeout=cap,
    )  # fmt: skip
    if replay == 0:
        print(
            f"warning: '{mode}' violation did not replay; shrink may stall",
            file=sys.stderr,
        )
    bombadil(
        "shrink", *FLAGS, "--trace", f"{out}/{mode}", f"--output-path={out}/{mode}-shrunk",
        "--output-path-overwrite", url, SPEC, timeout=cap,
    )  # fmt: skip


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if not re.fullmatch(r"healthy|counter|notifications|form|leak", mode):
        sys.exit("usage: bombadil_job.py healthy|counter|notifications|form|leak")
    out = Path(os.environ.get("OUT", "bombadil-output"))
    out.mkdir(parents=True, exist_ok=True)
    limit = os.environ.get("TIME_LIMIT", "2m")
    export_frontend()
    serve()
    return run_healthy(out, limit) if mode == "healthy" else run_bug(mode, out, limit)


if __name__ == "__main__":
    sys.exit(main())
