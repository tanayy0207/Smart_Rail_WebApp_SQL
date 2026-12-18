import re

from .base_page import BasePage, By


class PnrStatusPage(BasePage):
    path = "/pnr-status.html"

    PNR = (By.ID, "pnr-number")
    CHECK = (By.CSS_SELECTOR, "button.search-button")
    RESULT = (By.ID, "result-container")
    ERROR = (By.ID, "error-message")
    TRAIN_NUMBER = (By.ID, "train-number")
    FROM = (By.ID, "from-station")
    TO = (By.ID, "to-station")
    CLASS = (By.ID, "class")
    PASSENGER_COUNT = (By.ID, "passenger-count")
    STATUS = (By.ID, "status-badge")

    def check(self, pnr: str):
        element = self.visible(self.PNR)
        element.clear()
        if pnr:
            self.type(self.PNR, pnr)
        self.click(self.CHECK)
        self.wait.until(lambda d: d.find_element(*self.RESULT).is_displayed()
                        or d.find_element(*self.ERROR).is_displayed())
        self._pause()
        return self

    def shows_result(self) -> bool:
        return self.is_visible(self.RESULT)

    def error_text(self) -> str:
        return self.text(self.ERROR) if self.is_visible(self.ERROR) else ""


class SchedulePage(BasePage):
    path = "/train-schedule.html"

    TRAIN_NUMBER = (By.ID, "trainNumber")
    SUBMIT = (By.CSS_SELECTOR, "#schedule-form button[type='submit']")
    CONTAINER = (By.ID, "schedule-container")
    ERROR = (By.ID, "error-message")
    TRAIN_NAME = (By.ID, "train-name")
    TRAIN_NUMBER_DISPLAY = (By.ID, "train-number-display")
    RUNS_ON = (By.ID, "runs-on")
    ROWS = (By.CSS_SELECTOR, "#schedule-body tr")

    def lookup(self, train_number: str):
        self.type(self.TRAIN_NUMBER, train_number)
        self.click(self.SUBMIT)
        self.wait.until(lambda d: d.find_element(*self.CONTAINER).is_displayed()
                        or d.find_element(*self.ERROR).is_displayed())
        self._pause()
        return self

    def shows_schedule(self) -> bool:
        return self.is_visible(self.CONTAINER)

    def rows(self) -> list[list[str]]:
        return [[cell.text for cell in row.find_elements(By.TAG_NAME, "td")] for row in self.find_all(self.ROWS)]

    def error_text(self) -> str:
        return self.text(self.ERROR) if self.is_visible(self.ERROR) else ""


class AvailabilityPage(BasePage):
    path = "/seat-availability.html"

    TRAIN_NUMBER = (By.ID, "trainNumber")
    DATE = (By.ID, "travelDate")
    CLASS = (By.ID, "ticketClass")
    SUBMIT = (By.CSS_SELECTOR, "#availabilityForm button[type='submit']")
    RESULT = (By.ID, "result")
    RESULT_TEXT = (By.ID, "availabilityResult")

    def check(self, train_number: str, iso_date: str, ticket_class: str):
        self.type(self.TRAIN_NUMBER, train_number)
        self.set_date(self.DATE, iso_date)
        self.select(self.CLASS, ticket_class)
        self.click(self.SUBMIT)
        self.visible(self.RESULT)
        self.wait_for_text(self.RESULT_TEXT)
        self._pause()
        return self.text(self.RESULT_TEXT)

    def available_seats(self, train_number: str, iso_date: str, ticket_class: str) -> int:
        text = self.check(train_number, iso_date, ticket_class)
        match = re.search(r"Available Seats:\s*(-?\d+)", text)
        if not match:
            raise AssertionError(f"Availability not shown, page said: {text!r}")
        return int(match.group(1))


class PassengerListPage(BasePage):
    path = "/passenger-list.html"

    TRAIN_NUMBER = (By.ID, "train-number")
    DATE = (By.ID, "travel-date")
    SUBMIT = (By.CSS_SELECTOR, "#search-form button[type='submit']")
    RESULTS = (By.ID, "results-container")
    ROWS = (By.CSS_SELECTOR, "#passenger-list table.passenger-table tbody tr")
    NO_RESULTS = (By.CSS_SELECTOR, "#passenger-list .no-results")

    def search(self, train_number: str, iso_date: str):
        self.type(self.TRAIN_NUMBER, train_number)
        self.set_date(self.DATE, iso_date)
        self.click(self.SUBMIT)
        self.visible(self.RESULTS)
        self.wait.until(lambda d: d.find_elements(*self.ROWS) or d.find_elements(*self.NO_RESULTS))
        self._pause()
        return self

    def rows(self) -> list[dict]:
        keys = ["pnr", "name", "age", "gender", "class", "status"]
        return [
            dict(zip(keys, (cell.text for cell in row.find_elements(By.TAG_NAME, "td"))))
            for row in self.find_all(self.ROWS)
        ]

    def has_no_results(self) -> bool:
        return self.is_visible(self.NO_RESULTS)
