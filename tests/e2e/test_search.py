import pytest

from pages import BookingPage, SearchPage


@pytest.mark.smoke
def test_home_page_shows_search_form(page):
    search = page(SearchPage).open()
    assert "Indian Railways" in search.driver.title
    for locator in (SearchPage.SOURCE, SearchPage.DESTINATION, SearchPage.DATE, SearchPage.SUBMIT):
        assert search.find(locator).is_displayed()


@pytest.mark.smoke
def test_search_lists_trains_for_route(page, cfg, train):
    search = page(SearchPage).open().search(cfg.source_station, cfg.destination_station, cfg.travel_date)
    cards = search.cards()
    assert cards, "Expected at least one train for the route"
    card = search.card_for(train.plain_number, train.display_date)
    assert train.source_code in card.text
    assert train.destination_code in card.text
    assert card.name == train.name


def test_search_matches_partial_station_names(page, cfg, train):
    search = page(SearchPage).open().search(
        cfg.source_station[:5], cfg.destination_station[:4], cfg.travel_date
    )
    numbers = {card.number for card in search.cards()}
    assert train.plain_number in numbers


def test_search_results_are_sorted_by_travel_date(page, cfg, train):
    search = page(SearchPage).open().search(cfg.source_station, cfg.destination_station, cfg.travel_date)
    dates = [card.travel_date.split("/")[::-1] for card in search.cards()]
    assert dates == sorted(dates)


def test_search_with_unknown_station_shows_empty_state(page, cfg):
    search = page(SearchPage).open().search("Zzyzx Junction", "Nowhere Halt", cfg.travel_date)
    assert search.has_no_trains_message()
    assert "No trains found" in search.no_trains_text()
    assert search.cards() == []


def test_book_now_carries_train_details_to_booking_page(page, cfg, train):
    search = page(SearchPage).open().search(cfg.source_station, cfg.destination_station, cfg.travel_date)
    search.click(search.card_for(train.plain_number, train.display_date).book_button)

    booking = page(BookingPage).wait_until_ready()
    assert "/booking.html" in booking.driver.current_url
    assert booking.text(BookingPage.TRAIN_NUMBER).strip("'\"") == train.plain_number
    assert booking.text(BookingPage.TRAIN_NAME) == train.name
    assert train.source_code in booking.text(BookingPage.SOURCE)
    assert train.destination_code in booking.text(BookingPage.DESTINATION)
    assert booking.text(BookingPage.TRAVEL_DATE) == train.display_date
