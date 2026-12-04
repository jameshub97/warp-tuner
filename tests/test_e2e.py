"""End-to-end tests in a real browser (Playwright).

Skipped automatically if Playwright isn't installed. To run them:
    pip install -r requirements-dev.txt
    python -m playwright install chromium
    pytest
"""

import threading

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from werkzeug.serving import make_server  # noqa: E402

from app import app  # noqa: E402


@pytest.fixture(scope="module")
def base_url():
    # The same way run.py serves it: local only, on a free port.
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture()
def page(browser):
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: (errors.append(f"unexpected dialog: {d.message}"), d.dismiss()))
    yield page
    page.close()
    assert errors == [], f"Errors in the page: {errors}"


def test_calculate_shows_a_tune(page, base_url):
    page.goto(base_url)
    page.get_by_role("button", name="Calculate Tune").click()
    tune = page.locator("#tuneData")
    sync_api.expect(tune).to_contain_text("Front Spring")
    sync_api.expect(tune).not_to_contain_text("undefined")
    sync_api.expect(tune).not_to_contain_text("NaN")


def test_a_cleared_field_shows_a_clear_message(page, base_url):
    # Before the fix, an empty weight field crashed the calculation.
    page.goto(base_url)
    page.locator("#weight").fill("")
    page.get_by_role("button", name="Calculate Tune").click()
    sync_api.expect(page.get_by_role("alert")).to_contain_text("weight must be a number")
    sync_api.expect(page.locator("#tuneData")).to_be_empty()


def test_download_csv(page, base_url):
    page.goto(base_url)
    with page.expect_download() as download:
        page.get_by_role("button", name="Download CSV").click()
    assert download.value.suggested_filename.startswith("car_tune_")


def test_engine_builder_estimates_power(page, base_url):
    page.goto(f"{base_url}/engine-builder")
    page.get_by_role("button", name="Estimate Build").click()
    sync_api.expect(page.locator("#m_hp")).to_contain_text("hp")
