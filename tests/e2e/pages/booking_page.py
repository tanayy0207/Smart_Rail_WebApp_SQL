from urllib.parse import urlencode

from .base_page import BasePage, By, parse_rupees


class BookingPage(BasePage):
    path = "/booking.html"

    TRAIN_NUMBER = (By.ID, "train-number")
    TRAIN_NAME = (By.ID, "train-name")
    SOURCE = (By.ID, "source-station")
    DESTINATION = (By.ID, "destination-station")
    TRAVEL_DATE = (By.ID, "travel-date")
    TRAVEL_CLASS = (By.ID, "travel-class")
    PASSENGER_FORMS = (By.CSS_SELECTOR, "#passengers-container .passenger-form")
    ADD_PASSENGER = (By.CSS_SELECTOR, "button.add-passenger")
    BASE_FARE = (By.ID, "base-fare")
    TOTAL_FARE = (By.ID, "total-fare")
    CONCESSION_ROWS = (By.CSS_SELECTOR, "#concession-details .fare-row")
    UPI_ID = (By.ID, "upi-id")
    BANK = (By.ID, "bank-select")
    SUBMIT = (By.CSS_SELECTOR, "#booking-form button[type='submit']")

    def open_for(self, train):
        query = "?" + urlencode({
            "train_number": train.number,
            "train_name": train.name,
            "source_code": train.source_code,
            "source_name": train.source_name,
            "destination_code": train.destination_code,
            "destination_name": train.destination_name,
            "display_date": train.display_date,
        })
        self.open(query)
        self.wait_until_ready()
        return self

    def wait_until_ready(self):
        self.wait.until(lambda d: len(d.find_elements(*self.PASSENGER_FORMS)) >= 1)
        return self

    def passenger_count(self) -> int:
        return len(self.find_all(self.PASSENGER_FORMS))

    def passenger_headings(self) -> list[str]:
        return [form.find_element(By.TAG_NAME, "h4").text for form in self.find_all(self.PASSENGER_FORMS)]

    def choose_class(self, travel_class: str):
        self.select(self.TRAVEL_CLASS, travel_class)

    def add_passenger(self):
        before = self.passenger_count()
        self.click(self.ADD_PASSENGER)
        if before < 6:
            self.wait.until(lambda d: len(d.find_elements(*self.PASSENGER_FORMS)) == before + 1)

    def remove_passenger(self, index: int):
        form = self.find_all(self.PASSENGER_FORMS)[index - 1]
        self.click(form.find_element(By.CSS_SELECTOR, ".remove-passenger"))

    def fill_passenger(self, index: int, name: str, age: int, gender: str = "M", concession: str = "none"):
        self.type((By.ID, f"name-{index}"), name)
        self.type((By.ID, f"age-{index}"), str(age))
        self.select((By.ID, f"gender-{index}"), gender)
        self.select((By.ID, f"concession-{index}"), concession)

    def set_concession(self, index: int, concession: str):
        self.select((By.ID, f"concession-{index}"), concession)

    def base_fare(self) -> float:
        return parse_rupees(self.text(self.BASE_FARE))

    def total_fare(self) -> float:
        return parse_rupees(self.text(self.TOTAL_FARE))

    def concession_rows(self) -> list[str]:
        return [row.text for row in self.find_all(self.CONCESSION_ROWS)]

    def choose_payment(self, mode: str):
        # The radio inputs are styled through their labels, so click the label.
        self.click((By.CSS_SELECTOR, f"label[for='{mode}']"))

    def pay_by_upi(self, upi_id: str = "tester@okaxis"):
        self.choose_payment("upi")
        self.type(self.UPI_ID, upi_id)

    def submit(self):
        self.click(self.SUBMIT)
