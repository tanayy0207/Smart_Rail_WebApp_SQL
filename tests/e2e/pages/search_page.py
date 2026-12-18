import re
from dataclasses import dataclass

from selenium.webdriver.remote.webelement import WebElement

from .base_page import BasePage, By


@dataclass
class TrainCard:
    element: WebElement
    name: str
    number: str
    travel_date: str  # DD/MM/YYYY as rendered
    duration: str
    text: str

    @property
    def book_button(self) -> WebElement:
        return self.element.find_element(By.CSS_SELECTOR, "a.book-button")


class SearchPage(BasePage):
    path = "/"

    SOURCE = (By.ID, "sourceStation")
    DESTINATION = (By.ID, "destinationStation")
    DATE = (By.ID, "travelDate")
    SUBMIT = (By.CSS_SELECTOR, "#search-form button[type='submit']")
    CARDS = (By.CSS_SELECTOR, "#results .train-card")
    NO_TRAINS = (By.CSS_SELECTOR, "#results .no-trains")

    def search(self, source: str, destination: str, iso_date: str):
        self.type(self.SOURCE, source)
        self.type(self.DESTINATION, destination)
        self.set_date(self.DATE, iso_date)
        self.click(self.SUBMIT)
        self.wait.until(lambda d: d.find_elements(*self.CARDS) or d.find_elements(*self.NO_TRAINS))
        return self

    def has_no_trains_message(self) -> bool:
        return self.is_visible(self.NO_TRAINS)

    def no_trains_text(self) -> str:
        return self.text(self.NO_TRAINS)

    def cards(self) -> list[TrainCard]:
        cards = []
        for element in self.find_all(self.CARDS):
            heading = element.find_element(By.TAG_NAME, "h3").text
            text = element.text
            name_match = re.match(r"\s*(.*?)\s*\(", heading)
            number_match = re.search(r"\((?:'|\")?(\d+)(?:'|\")?\)", heading)
            date_match = re.search(r"Travel Date:\s*(\d{2}/\d{2}/\d{4})", text)
            duration_match = re.search(r"Duration:\s*(\S+)", text)
            cards.append(TrainCard(
                element=element,
                name=name_match.group(1) if name_match else heading,
                number=number_match.group(1) if number_match else "",
                travel_date=date_match.group(1) if date_match else "",
                duration=duration_match.group(1) if duration_match else "",
                text=text,
            ))
        return cards

    def card_for(self, train_number: str, display_date: str) -> TrainCard:
        for card in self.cards():
            if card.number == train_number and card.travel_date == display_date:
                return card
        raise AssertionError(f"No result card for train {train_number} on {display_date}")
