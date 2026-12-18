from urllib.parse import parse_qs, urlparse

from .base_page import BasePage, By, parse_rupees


class TicketPage(BasePage):
    path = "/show-ticket.html"

    CONTENT = (By.ID, "ticket-content")
    ERROR = (By.ID, "error-message")
    STATUS = (By.ID, "ticket-status")
    PNR = (By.ID, "pnr-number")
    TRAIN_NUMBER = (By.ID, "train-number")
    TRAIN_NAME = (By.ID, "train-name")
    FROM = (By.ID, "from-station")
    TO = (By.ID, "to-station")
    CLASS = (By.ID, "ticket-class")
    PASSENGER_COUNT = (By.ID, "passenger-count")
    TOTAL_FARE = (By.ID, "total-fare")
    TRANSACTION_ID = (By.ID, "transaction-id")
    PASSENGERS = (By.CSS_SELECTOR, "#passenger-list .passenger-item")
    CANCEL = (By.CSS_SELECTOR, "#action-buttons .btn-cancel")
    LOGIN_TO_CANCEL = (By.CSS_SELECTOR, "#action-buttons .btn-login")

    def open_pnr(self, pnr: str):
        self.open(f"?pnr={pnr}")
        return self.wait_until_loaded()

    def wait_until_loaded(self):
        self.wait.until(lambda d: d.find_element(*self.CONTENT).is_displayed()
                        or d.find_element(*self.ERROR).is_displayed())
        self._pause()
        return self

    def pnr_from_url(self) -> str:
        return parse_qs(urlparse(self.driver.current_url).query).get("pnr", [""])[0]

    def shows_ticket(self) -> bool:
        return self.is_visible(self.CONTENT)

    def error_text(self) -> str:
        return self.text(self.ERROR) if self.is_visible(self.ERROR) else ""

    def field(self, locator) -> str:
        return self.text(locator)

    def total_fare(self) -> float:
        return parse_rupees(self.text(self.TOTAL_FARE))

    def passenger_texts(self) -> list[str]:
        return [item.text for item in self.find_all(self.PASSENGERS)]

    def can_cancel(self) -> bool:
        return self.is_visible(self.CANCEL)

    def cancel(self) -> str:
        """Cancel through the UI and return the confirmation alert text."""
        self.click(self.CANCEL)
        self.wait_for_alert().accept()  # "Are you sure you want to cancel this ticket?"
        result = self.wait_for_alert()
        message = result.text
        result.accept()
        return message
