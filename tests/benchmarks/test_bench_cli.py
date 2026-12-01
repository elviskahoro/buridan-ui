"""CodSpeed benchmarks for the `buridan` CLI: theme presets, component
dependency resolution and project patching.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.registry.components import COMPONENT_REGISTRY
from cli.main import (
    _inject_via_ast,
    _merge_theme_css,
    add_components_to_project,
    decode_seed,
    generate_theme_css,
    resolve_dependencies,
)
from cli.scrollbar_css import SCROLLBAR_CSS
from cli.shimmer_css import SHIMMER_CSS
from cli.tailwind_config import TAILWIND_CONFIG_SNIPPET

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


@pytest.mark.benchmark
def test_merge_theme_css_reapply(benchmark: BenchmarkFixture) -> None:
    # A globals.css that already holds a theme and the `buridan init` utilities,
    # as `buridan apply` sees it when switching presets.
    current = f"{generate_theme_css('b0')}\n\n{SHIMMER_CSS}\n{SCROLLBAR_CSS}"
    theme_css = generate_theme_css("yIhaS4nqy")

    merged = benchmark(_merge_theme_css, current, theme_css)

    assert merged.count(":root {") == 1


def test_resolve_dependencies_all_components(benchmark: BenchmarkFixture) -> None:
    names = sorted(COMPONENT_REGISTRY)

    files = benchmark(resolve_dependencies, names, COMPONENT_REGISTRY)

    assert files


def test_patch_rxconfig_ast(benchmark: BenchmarkFixture) -> None:
    snippet = TAILWIND_CONFIG_SNIPPET.strip().rstrip(",")

    patched = benchmark(_inject_via_ast, RXCONFIG, snippet)

    assert patched is not None


def test_add_components_to_project(
    benchmark: BenchmarkFixture,
    tmp_path: Path,
) -> None:
    (tmp_path / "rxconfig.py").write_text(RXCONFIG)
    names = ["button", "dialog", "menu", "select", "tabs", "autocomplete"]

    ok = benchmark(add_components_to_project, names, tmp_path)

    assert ok
