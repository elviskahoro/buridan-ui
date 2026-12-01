"""CodSpeed benchmarks for building and rendering Buridan UI components.

Every page of a Reflex app that uses these components pays this cost when the
app compiles, so each benchmark builds a documented example and renders it to
the dict that Reflex turns into JSX.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.www.library.blocks.bar_chart_01 import bar_chart_01
from app.www.library.examples.autocomplete_large_list import autocomplete_large_list
from app.www.library.examples.button_sizes import button_size
from app.www.library.examples.context_menu_submenu import context_menu_submenu
from app.www.library.examples.dialog_sticky_footer import dialog_sticky_footer
from app.www.library.examples.menu_submenu import menu_submenu
from app.www.library.examples.select_groups import select_groups
from app.www.library.examples.tabs_basic import tabs_basic
from components.ui.button import button
from tests.render_helpers import render_dict

if TYPE_CHECKING:
    from collections.abc import Callable

    import reflex as rx

EXAMPLES: dict[str, Callable[[], rx.Component]] = {
    "button_sizes": button_size,
    "dialog_sticky_footer": dialog_sticky_footer,
    "menu_submenu": menu_submenu,
    "context_menu_submenu": context_menu_submenu,
    "select_groups": select_groups,
    "tabs_basic": tabs_basic,
    "autocomplete_large_list": autocomplete_large_list,
    "bar_chart_01": bar_chart_01,
}


@pytest.mark.benchmark
@pytest.mark.parametrize("name", list(EXAMPLES))
def test_build_and_render_example(name: str) -> None:
    rendered = render_dict(EXAMPLES[name]())
    assert rendered


@pytest.mark.benchmark
def test_create_button_variants() -> None:
    variants = ["default", "destructive", "outline", "secondary", "ghost", "link"]
    sizes = ["default", "xs", "sm", "lg", "icon"]
    for variant in variants:
        for size in sizes:
            button("Click", variant=variant, size=size)
