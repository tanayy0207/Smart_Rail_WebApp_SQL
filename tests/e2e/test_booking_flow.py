import re

import pytest

from pages import BookingPage, SearchPage, TicketPage


@pytest.mark.smoke
def test_guest_is_asked_to_log_in_before_booking(page, train):
    booking = page(BookingPage).open_for(train)
    booking.fill_passenger(1, "Guest Traveller", 40, "M")
    booking.pay_by_upi()
    booking.submit()

    prompt = booking.wait_for_alert()
    assert "Please login to book tickets" in prompt.text
    prompt.accept()
    assert booking.wait_for_url_contains("/login.html")


def test_logged_in_user_books_ticket_end_to_end(page, cfg, train, logged_in, cleanup_pnrs):
    search = page(SearchPage).open().search(cfg.source_station, cfg.destination_station, cfg.travel_date)
    search.click(search.card_for(train.plain_number, train.display_date).book_button)

    booking = page(BookingPage).wait_until_ready()
    booking.choose_class("sleeper")
    booking.fill_passenger(1, "Riya Sharma", 27, "F")
    booking.add_passenger()
    booking.fill_passenger(2, "Kabir Sharma", 30, "M")
    booking.pay_by_upi("riya.sharma@okhdfc")
    booking.submit()

    assert booking.wait_for_url_contains("/show-ticket.html", timeout=15), "Booking did not reach the ticket page"
    ticket = page(TicketPage).wait_until_loaded()
    pnr = ticket.pnr_from_url()
    cleanup_pnrs.append(pnr)

    assert ticket.shows_ticket(), ticket.error_text()
    assert re.fullmatch(r"\d{10}", pnr)
    assert ticket.field(TicketPage.PNR) == pnr
    assert ticket.field(TicketPage.STATUS) == "CONFIRMED"
    assert ticket.field(TicketPage.TRAIN_NUMBER).strip("'\"") == train.plain_number
    assert ticket.field(TicketPage.TRAIN_NAME) == train.name
    assert ticket.field(TicketPage.FROM) == train.source_code
    assert ticket.field(TicketPage.TO) == train.destination_code
    assert ticket.field(TicketPage.CLASS) == "Sleeper (SL)"
    assert ticket.field(TicketPage.PASSENGER_COUNT) == "2"
    assert ticket.field(TicketPage.TRANSACTION_ID).startswith("TXN")
    passengers = ticket.passenger_texts()
    assert len(passengers) == 2
    assert "Riya Sharma" in passengers[0] and "Female" in passengers[0]
    assert "Kabir Sharma" in passengers[1] and "Male" in passengers[1]
    assert ticket.can_cancel()


def test_booking_requires_passenger_details(page, train, logged_in):
    booking = page(BookingPage).open_for(train)
    booking.pay_by_upi()
    booking.submit()
    assert "/booking.html" in booking.driver.current_url
    assert booking.run_js("return document.getElementById('name-1').validity.valueMissing")


def test_booking_requires_a_payment_mode(page, train, logged_in):
    booking = page(BookingPage).open_for(train)
    booking.fill_passenger(1, "Neha Gupta", 22, "F")
    booking.submit()
    assert "/booking.html" in booking.driver.current_url
    assert booking.run_js("return document.getElementById('upi').validity.valueMissing")
