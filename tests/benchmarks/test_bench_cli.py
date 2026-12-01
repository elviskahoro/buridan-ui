"""CodSpeed benchmarks for the `buridan` CLI: theme presets, component
dependency resolution and project patching.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.registry.components import COMPONENT_REGISTRY
from cli.main import (
    add_components_to_project,
    cmd_apply,
    decode_seed,
    generate_theme_css,
    patch_rxconfig,
    resolve_dependencies,
)
from cli.scrollbar_css import SCROLLBAR_CSS
from cli.shimmer_css import SHIMMER_CSS

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_codspeed import BenchmarkFixture

# Valid 9-character seeds as produced by the theme builder, plus the default.
PRESETS = ["b0", "yIhaS4nqy", "4Mraui1L4", "R20a1lGZT"]

RXCONFIG = """import reflex as rx

config = rx.Config(
    app_name="my_app",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ],
)
"""


def test_presets_are_valid() -> None:
    for preset in PRESETS:
        assert decode_seed(preset) is not None, preset


@pytest.mark.benchmark
def test_generate_theme_css_presets() -> None:
    for preset in PRESETS:
        generate_theme_css(preset)


def test_apply_preset_over_existing_theme(
    benchmark: BenchmarkFixture,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A project after `buridan init` and a first `buridan apply`, switching to
    # another preset: the existing theme block is replaced in place.
    (tmp_path / "rxconfig.py").write_text(RXCONFIG)
    (tmp_path / "assets").mkdir()
    css_path = tmp_path / "assets" / "globals.css"
    current = f"{generate_theme_css('b0')}\n\n{SHIMMER_CSS}\n{SCROLLBAR_CSS}"
    monkeypatch.chdir(tmp_path)

    def run() -> None:
        css_path.write_text(current)
        cmd_apply("yIhaS4nqy")

    benchmark(run)

    assert css_path.read_text().count(":root {") == 1


def test_resolve_dependencies_all_components(benchmark: BenchmarkFixture) -> None:
    names = sorted(COMPONENT_REGISTRY)

    files = benchmark(resolve_dependencies, names, COMPONENT_REGISTRY)

    assert files


def test_patch_rxconfig(benchmark: BenchmarkFixture, tmp_path: Path) -> None:
    config_path = tmp_path / "rxconfig.py"

    def run() -> None:
        config_path.write_text(RXCONFIG)
        patch_rxconfig(config_path)

    benchmark(run)

    assert "TailwindConfig" in config_path.read_text()


def test_add_components_to_project(
    benchmark: BenchmarkFixture,
    tmp_path: Path,
) -> None:
    (tmp_path / "rxconfig.py").write_text(RXCONFIG)
    names = ["button", "dialog", "menu", "select", "tabs", "autocomplete"]

    ok = benchmark(add_components_to_project, names, tmp_path)

    assert ok
