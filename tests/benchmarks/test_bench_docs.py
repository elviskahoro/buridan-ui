"""CodSpeed benchmarks for turning the markdown docs into Reflex components.

The docs site parses every page in `docs/` at startup (`app/www/generator.py`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.www import constants
from app.www.frontmatter import parse_frontmatter
from app.www.parser import DocParser
from app.www.style import HeadingIdRegistry, iter_heading_segments

if TYPE_CHECKING:
    from pytest_codspeed import BenchmarkFixture

PAGES = ["components/button", "components/menu", "charts/bar_chart"]


@pytest.fixture(scope="module")
def parser() -> DocParser:
    return DocParser(
        dynamic_load_dirs=[constants.DOCS_LIBRARY_ROOT, constants.COMPONENTS_ROOT],
    )


def _page(page: str) -> str:
    return (constants.DOCS_BASE_DIR / f"{page}.md").read_text()


@pytest.mark.parametrize("page", PAGES)
def test_parse_and_render_page(
    benchmark: BenchmarkFixture,
    parser: DocParser,
    page: str,
) -> None:
    content = _page(page)

    def run() -> int:
        _, body = parse_frontmatter(content)
        registry = HeadingIdRegistry()
        for kind, payload in iter_heading_segments(body):
            if kind == "heading":
                registry.register(payload[1])
        return len(parser.parse_and_render(body, heading_registry=registry))

    assert benchmark(run) > 0
