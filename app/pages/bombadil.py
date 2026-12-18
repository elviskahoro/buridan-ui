"""Fixtures page for Bombadil (https://github.com/antithesishq/bombadil).

The site is a static export with ``enable_state=False``, so the fixtures are
plain DOM driven by one inline script (event delegation on ``document``).
Stable ``id`` / ``data-*`` hooks let ``bombadil/specification.ts`` extract
state. Visit ``/bombadil?bug=counter`` (or ``notifications`` / ``form`` /
``leak``) to switch on a deliberate defect and confirm Bombadil finds it.
"""

# pyright: reportUnknownMemberType=false
# Reason: Reflex element stubs are partially unknown (same as rxconfig.py).

from __future__ import annotations

import reflex as rx

MAX_NOTIFICATIONS = 5
MAX_COUNTER = 3
LEAK_BATCH = 400

_SCRIPT = f"""
(() => {{
  const MAX_COUNTER = {MAX_COUNTER}, MAX_NOTIFICATIONS = {MAX_NOTIFICATIONS}, LEAK_BATCH = {LEAK_BATCH};
  const KNOWN = ["counter", "notifications", "form", "leak"];
  const q = new URLSearchParams(location.search).get("bug") || "";
  const bug = KNOWN.includes(q) ? q : "";
  const $ = (s) => document.querySelector(s);
  let counter = 0, seq = 0, loading = false;
  const setText = (s, t) => {{ const e = $(s); if (e) e.textContent = t; }};
  const render = () => setText("#counter-value", String(counter));
  const mark = () => setText("#active-bug", bug);
  mark();
  const actions = {{
    "counter-increment": () => {{ if (counter < MAX_COUNTER) counter++; render(); }},
    "counter-decrement": () => {{ counter = bug === "counter" ? counter - 1 : Math.max(0, counter - 1); render(); }},
    "counter-reset": () => {{ counter = 0; render(); }},
    "notify": () => {{
      const ul = $("#notifications"); if (!ul) return;
      const li = document.createElement("li");
      li.className = "rounded border px-3 py-1 text-sm";
      li.setAttribute("data-notification", "true");
      li.textContent = "Notification " + (++seq);
      ul.appendChild(li);
      if (bug !== "notifications") while (ul.children.length > MAX_NOTIFICATIONS) ul.removeChild(ul.firstChild);
    }},
    "dismiss-all": () => {{ const ul = $("#notifications"); if (ul) ul.replaceChildren(); }},
    "load-data": () => {{
      if (loading) return;
      loading = true;
      setText("#loading", "Loading\\u2026");
      setText("#loaded", "");
      setTimeout(() => {{
        if (bug === "leak") {{
          const bin = $("#leak-bin");
          for (let i = 0; i < LEAK_BATCH; i++) bin && bin.appendChild(document.createElement("span"));
        }}
        setText("#loading", "");
        setText("#loaded", "Data loaded");
        loading = false;
      }}, 500);
    }},
  }};
  document.addEventListener("click", (ev) => {{
    const t = ev.target.closest && ev.target.closest("[data-testid]");
    const fn = t && actions[t.getAttribute("data-testid")];
    if (fn) fn();
  }});
  document.addEventListener("input", (ev) => {{
    if (ev.target.id === "name-input" && bug !== "form") setText("#name-error", "");
  }});
  document.addEventListener("submit", (ev) => {{
    if (ev.target.id !== "name-form") return;
    ev.preventDefault();
    const v = ($("#name-input") || {{value: ""}}).value.trim();
    if (!v) {{ setText("#name-error", "Name is required"); return; }}
    if (bug !== "form") setText("#name-error", "");
    setText("#submitted-name", v);
  }});
}})();
"""

_BTN = "rounded-md border px-3 py-1 text-sm"


def _btn(label: str, testid: str) -> rx.Component:
    return rx.el.button(label, type="button", data_testid=testid, class_name=_BTN)


def _section(title: str, blurb: str, *children: rx.Component) -> rx.Component:
    return rx.el.section(
        rx.el.h2(title, class_name="text-xl font-semibold"),
        rx.el.p(blurb, class_name="text-sm text-muted-foreground"),
        *children,
        class_name="flex flex-col gap-3",
    )


def page() -> rx.Component:
    """Render the Bombadil fixtures page."""
    return rx.el.main(
        rx.el.div(
            rx.el.h1(
                "Bombadil fixtures",
                class_name="text-4xl font-semibold tracking-tight",
            ),
            rx.el.p(
                "Widgets with stable selectors for property-based testing. "
                "Append ?bug=counter, notifications, form or leak to inject a defect.",
                class_name="text-muted-foreground",
            ),
            rx.el.p("", id="active-bug", class_name="text-xs text-muted-foreground"),
            class_name="flex flex-col gap-2",
        ),
        _section(
            "Counter",
            f"Invariant: the value stays within 0..{MAX_COUNTER}.",
            rx.el.div(
                rx.el.span(
                    "0",
                    id="counter-value",
                    class_name="text-3xl font-semibold tabular-nums",
                ),
                _btn("Increment", "counter-increment"),
                _btn("Decrement", "counter-decrement"),
                _btn("Reset", "counter-reset"),
                class_name="flex items-center gap-3",
            ),
        ),
        _section(
            "Notifications",
            f"Invariant: never more than {MAX_NOTIFICATIONS} are shown.",
            rx.el.div(
                _btn("Notify", "notify"),
                _btn("Dismiss all", "dismiss-all"),
                class_name="flex gap-3",
            ),
            rx.el.ul(id="notifications", class_name="flex flex-col gap-2"),
        ),
        _section(
            "Form validation",
            "Guarantee: the error message disappears once valid input is submitted.",
            rx.el.form(
                rx.el.input(
                    id="name-input",
                    placeholder="Your name",
                    max_length=40,
                    class_name="h-9 rounded-md border bg-transparent px-3 text-sm",
                ),
                rx.el.button(
                    "Submit",
                    type="submit",
                    data_testid="name-submit",
                    class_name=_BTN,
                ),
                id="name-form",
                class_name="flex gap-3",
            ),
            rx.el.p("", id="name-error", role="alert", class_name="text-sm"),
            rx.el.p("", id="submitted-name", class_name="text-sm"),
        ),
        _section(
            "Async loading",
            "Liveness: the spinner always goes away and data eventually appears.",
            _btn("Load data", "load-data"),
            rx.el.p("", id="loading", class_name="text-sm"),
            rx.el.p("", id="loaded", class_name="text-sm"),
            rx.el.div(id="leak-bin", hidden=True),
        ),
        rx.script(_SCRIPT),
        class_name="mx-auto flex max-w-3xl flex-col gap-12 px-6 py-16",
    )
