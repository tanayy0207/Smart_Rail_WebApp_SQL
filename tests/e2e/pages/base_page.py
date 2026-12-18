import re
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

Locator = tuple[str, str]


def parse_rupees(text: str) -> float:
    match = re.search(r"[\d,]+(?:\.\d+)?", text)
    if not match:
        raise ValueError(f"No amount in {text!r}")
    return float(match.group(0).replace(",", ""))


class BasePage:
    path = "/"

    def __init__(self, driver: WebDriver, base_url: str, timeout: float = 10, step_delay: float = 0.0):
        self.driver = driver
        self.base_url = base_url
        self.timeout = timeout
        self.step_delay = step_delay
        self.wait = WebDriverWait(driver, timeout)

    def open(self, query: str = ""):
        self.driver.get(f"{self.base_url}{self.path}{query}")
        self._pause()
        return self

    def _pause(self):
        if self.step_delay:
            time.sleep(self.step_delay)

    def _highlight(self, element: WebElement):
        # Only used for slowed-down demo runs so a recording shows what is being touched.
        if self.step_delay:
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});"
                "arguments[0].style.outline = '3px solid #f97316';"
                "arguments[0].style.outlineOffset = '2px';",
                element,
            )
            time.sleep(min(self.step_delay, 0.6))
            self.driver.execute_script("arguments[0].style.outline = '';", element)

    def find(self, locator: Locator) -> WebElement:
        return self.wait.until(EC.presence_of_element_located(locator))

    def find_all(self, locator: Locator) -> list[WebElement]:
        return self.driver.find_elements(*locator)

    def visible(self, locator: Locator) -> WebElement:
        return self.wait.until(EC.visibility_of_element_located(locator))

    def is_visible(self, locator: Locator) -> bool:
        elements = self.driver.find_elements(*locator)
        return bool(elements) and elements[0].is_displayed()

    def click(self, locator: Locator | WebElement):
        element = locator if isinstance(locator, WebElement) else self.wait.until(EC.element_to_be_clickable(locator))
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        self._highlight(element)
        element.click()
        self._pause()

    def type(self, locator: Locator, text: str):
        element = self.visible(locator)
        self._highlight(element)
        element.clear()
        element.send_keys(str(text))
        self._pause()

    def select(self, locator: Locator, value: str):
        element = self.visible(locator)
        self._highlight(element)
        Select(element).select_by_value(value)
        self._pause()

    def set_date(self, locator: Locator, iso_date: str):
        # Typing into <input type="date"> depends on the browser locale; setting the
        # value and firing the events the page listens for is locale-independent.
        element = self.visible(locator)
        self._highlight(element)
        self.driver.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            element,
            iso_date,
        )
        self._pause()

    def text(self, locator: Locator) -> str:
        return self.find(locator).text.strip()

    def wait_for_text(self, locator: Locator, timeout: float | None = None) -> str:
        WebDriverWait(self.driver, timeout or self.timeout).until(
            lambda d: d.find_element(*locator).text.strip() != ""
        )
        return self.text(locator)

    def wait_for_alert(self, timeout: float | None = None) -> Alert:
        return WebDriverWait(self.driver, timeout or self.timeout).until(EC.alert_is_present())

    def becomes_visible(self, locator: Locator, timeout: float | None = None) -> bool:
        try:
            WebDriverWait(self.driver, timeout or self.timeout).until(EC.visibility_of_element_located(locator))
            return True
        except TimeoutException:
            return False

    def wait_for_url_contains(self, fragment: str, timeout: float | None = None) -> bool:
        try:
            WebDriverWait(self.driver, timeout or self.timeout).until(EC.url_contains(fragment))
            return True
        except TimeoutException:
            return False

    def run_js(self, script: str, *args):
        return self.driver.execute_script(script, *args)

    def is_logged_in(self) -> bool:
        return bool(self.run_js("return fetch('/check-login').then(r => r.json()).then(d => d.isLoggedIn);"))


__all__ = ["BasePage", "By", "Locator", "parse_rupees"]
