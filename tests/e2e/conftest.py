import sys
from datetime import datetime
from pathlib import Path

import pytest
import requests
from selenium import webdriver

sys.path.insert(0, str(Path(__file__).parent))

from api import ApiClient, Train, new_user  # noqa: E402
from config import settings  # noqa: E402
from pages import LoginPage  # noqa: E402

REPORTS_DIR = Path(__file__).parent / "reports"


@pytest.fixture(scope="session")
def cfg():
    return settings


@pytest.fixture(scope="session", autouse=True)
def app_is_running(cfg):
    try:
        requests.get(cfg.base_url, timeout=5).raise_for_status()
    except requests.RequestException as error:
        pytest.exit(f"Smart Rail is not reachable at {cfg.base_url} ({error}). Start it with `node server.js`.", 2)


@pytest.fixture(scope="session")
def api(cfg) -> ApiClient:
    return ApiClient(cfg.base_url)


@pytest.fixture(scope="session")
def test_user(cfg):
    user = new_user()
    result = ApiClient(cfg.base_url).register(user)
    assert result.get("success"), f"Could not create the test user: {result}"
    return user


@pytest.fixture(scope="session")
def train(cfg, api) -> Train:
    """A train on the configured route that runs, and has seats, on the travel date."""
    results = api.search(cfg.source_station, cfg.destination_station, cfg.travel_date)
    candidates = [r for r in results if r["actual_travel_date"].startswith(cfg.travel_date)]
    if cfg.train_number:
        candidates = [r for r in candidates if r["train_number"].strip("'\"") == cfg.train_number]
    for row in candidates:
        if (api.availability(row["train_number"], cfg.travel_date, "sleeper") or 0) > 1:
            return Train(
                number=row["train_number"],
                name=row["train_name"].strip(),
                source_code=row["source_code"],
                source_name=row["source_name"].strip(),
                destination_code=row["destination_code"],
                destination_name=row["destination_name"].strip(),
                travel_date=cfg.travel_date,
            )
    pytest.skip(
        f"No train from {cfg.source_station} to {cfg.destination_station} has seat inventory on "
        f"{cfg.travel_date}. Run `CALL update_train_inventory();` in MySQL, or set TRAVEL_DATE / "
        "SOURCE_STATION / DESTINATION_STATION to a route and date that has inventory."
    )


def _build_driver(cfg) -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    if cfg.headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1366,900")
    options.add_argument("--lang=en-GB")
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)
    return driver


@pytest.fixture
def driver(cfg, request):
    driver = _build_driver(cfg)
    yield driver
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        REPORTS_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        driver.save_screenshot(str(REPORTS_DIR / f"{request.node.name}-{stamp}.png"))
    driver.quit()


@pytest.fixture
def page(driver, cfg):
    """Factory: page(SearchPage) returns a page object bound to this test's browser."""
    def make(page_class):
        return page_class(driver, cfg.base_url, timeout=cfg.timeout, step_delay=cfg.step_delay)
    return make


@pytest.fixture
def logged_in(page, test_user, driver, cfg):
    login = page(LoginPage).open()
    login.login(test_user.email_id, test_user.password)
    assert login.succeeded(), f"Login failed: {login.error_text()}"
    login.wait.until(lambda d: d.current_url.rstrip("/") == cfg.base_url)
    return test_user


@pytest.fixture
def user_api(cfg, test_user) -> ApiClient:
    client = ApiClient(cfg.base_url)
    assert client.login(test_user).get("success"), "API login for the test user failed"
    return client


@pytest.fixture
def cleanup_pnrs(cfg):
    """Tests append any PNR they create; every one is cancelled afterwards."""
    pnrs: list[str] = []
    yield pnrs
    client = ApiClient(cfg.base_url)
    for pnr in pnrs:
        if client.ticket(pnr).get("success"):
            client.cancel(pnr)


@pytest.fixture
def booked_ticket(user_api, train, cleanup_pnrs):
    passengers = [{"name": "Asha Verma", "age": 31, "gender": "F"}]
    result = user_api.book(train, passengers, ticket_class="sleeper")
    assert result.get("success"), f"Fixture booking failed: {result}"
    cleanup_pnrs.append(result["pnr"])
    return {"pnr": result["pnr"], "passengers": passengers, "train": train, "ticket_class": "sleeper"}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
