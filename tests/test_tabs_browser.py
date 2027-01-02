"""Browser smoke tests for the shipped tab script.

To run the optional browser tests, install ``playwright`` and run
``playwright install chromium`` before ``pytest tests/test_tabs_browser.py``.
Set ``SD_TEST_CHROMIUM_EXECUTABLE`` to use an existing Chromium binary.
"""

import os

import pytest


@pytest.fixture
def tab_page():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        executable_path = os.environ.get("SD_TEST_CHROMIUM_EXECUTABLE")
        try:
            browser = pw.chromium.launch(executable_path=executable_path)
        except playwright.Error as exc:
            if not executable_path and "Executable doesn't exist" in str(exc):
                pytest.skip("Chromium not installed (run playwright install chromium)")
            raise
        with browser:
            yield browser.new_page()


QUERY_TABS = """
Test
====

.. tab-set::
   :sync-group: category

   .. tab-item:: A
      :name: first-a
      :sync: a

      First A.

   .. tab-item:: B
      :sync: b

      First B.

.. tab-set::
   :sync-group: category

   .. tab-item:: A2
      :sync: a

      Second A.

   .. tab-item:: B2
      :sync: b

      Second B.
"""


def _serve_tabs(sphinx_builder, page, body, **config):
    """Serve real Sphinx output and its script without a web server."""
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"], **config})
    builder.src_path.joinpath("index.rst").write_text(body, encoding="utf8")
    builder.build()
    index_url = "https://docs.example.invalid/index.html"

    def serve(route):
        url = route.request.url
        if url.split("?", 1)[0] == index_url:
            route.fulfill(path=builder.out_path / "index.html")
        elif (
            url.split("?", 1)[0]
            == "https://docs.example.invalid/_static/design-tabs.js"
        ):
            route.fulfill(path=builder.out_path / "_static/design-tabs.js")
        else:
            route.abort()

    page.route("**/*", serve)
    return index_url


def _selected_ids(page):
    return page.locator("input:checked + .sd-tab-label").evaluate_all(
        "labels => labels.map(label => label.getAttribute('data-sync-id'))"
    )


@pytest.mark.parametrize("storage", ["enabled", "disabled", "denied"])
def test_query_selects_synced_tabs_without_storage(sphinx_builder, tab_page, storage):
    config = {"sd_tabs_storage_prefix": ""} if storage == "disabled" else {}
    url = _serve_tabs(sphinx_builder, tab_page, QUERY_TABS, **config)
    if storage == "denied":
        tab_page.add_init_script(
            """Object.defineProperty(window, 'localStorage', {
                get() { throw new DOMException('Blocked', 'SecurityError'); }
            });"""
        )
    tab_page.goto(url)
    assert _selected_ids(tab_page) == ["a", "a"]
    if storage == "enabled":
        tab_page.evaluate("localStorage.setItem('sphinx-design-tab-id-category', 'a')")
    tab_page.goto(url + "?category=b")
    assert _selected_ids(tab_page) == ["b", "b"]
    if storage == "enabled":
        # The explicit selection still persists when storage is available.
        tab_page.goto(url)
        assert _selected_ids(tab_page) == ["b", "b"]
    # A fragment targeting a specific label still takes precedence.
    tab_page.goto(url + "?category=b#first-a")
    assert _selected_ids(tab_page) == ["a", "b"]
