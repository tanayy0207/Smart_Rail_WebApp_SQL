"""Confirmed defects, kept as strict xfail tests.

Each test asserts the correct behaviour. While the bug exists it is reported as
XFAIL; once the bug is fixed the test XPASSes, which fails the run (xfail_strict)
as a reminder to delete the marker.
"""
import pytest

from api import new_user
from pages import AvailabilityPage, BookingPage, PassengerListPage, RegisterPage, SearchPage, TicketPage

pytestmark = pytest.mark.known_defect


@pytest.mark.xfail(raises=AssertionError, reason="booking.html: the payment-validation submit listener returns early but the "
                          "separate booking listener still runs, so an invalid payment still books a ticket")
@pytest.mark.parametrize("mode, upi_id, expected_alert", [
    ("netbanking", None, "Please select a bank"),
    # The upi-id pattern attribute is not valid under the regex 'v' flag modern browsers use
    # for pattern, so the browser ignores it and only the JavaScript check catches this.
    ("upi", "not-a-upi-id", "Please enter a valid UPI ID"),
], ids=["netbanking-without-bank", "malformed-upi-id"])
def test_invalid_payment_does_not_book_ticket(page, train, logged_in, cleanup_pnrs, mode, upi_id, expected_alert):
    booking = page(BookingPage).open_for(train)
    booking.fill_passenger(1, "Payment Check", 35, "M")
    if upi_id:
        booking.pay_by_upi(upi_id)
    else:
        booking.choose_payment(mode)
    booking.submit()

    alert = booking.wait_for_alert()
    assert alert.text == expected_alert
    alert.accept()

    booked = booking.wait_for_url_contains("/show-ticket.html", timeout=5)
    if booked:
        cleanup_pnrs.append(page(TicketPage).pnr_from_url())
    assert not booked, "A ticket was booked even though payment validation failed"


@pytest.mark.xfail(raises=AssertionError, reason="server.js /book-ticket stores a flat 500 per passenger and ignores the class "
                          "and concession fare the booking page showed")
def test_ticket_fare_matches_fare_shown_at_booking(page, train, logged_in, cleanup_pnrs):
    booking = page(BookingPage).open_for(train)
    booking.choose_class("third_ac")
    booking.fill_passenger(1, "Fare Check", 20, "F", concession="student")
    quoted = booking.total_fare()
    booking.pay_by_upi()
    booking.submit()

    assert booking.wait_for_url_contains("/show-ticket.html", timeout=15)
    ticket = page(TicketPage).wait_until_loaded()
    cleanup_pnrs.append(ticket.pnr_from_url())
    assert quoted == 700
    assert ticket.total_fare() == quoted


@pytest.mark.xfail(raises=AssertionError, reason="booking.html: removing a passenger renumbers the headings but not the input ids, "
                          "so updateFare() looks up a missing #concession-N, throws, and leaves the old total")
def test_fare_updates_after_removing_a_passenger(page, train):
    booking = page(BookingPage).open_for(train)
    booking.add_passenger()
    booking.add_passenger()
    booking.remove_passenger(2)
    assert booking.passenger_count() == 2
    assert booking.total_fare() == 1000


@pytest.mark.xfail(raises=AssertionError, reason="after_ticket_insert decrements inventory by 1 per ticket, not per passenger "
                          "(cancel_ticket restores no_of_passenger seats, so counts drift upward)")
def test_multi_passenger_booking_reserves_one_seat_per_passenger(page, train, user_api, cleanup_pnrs):
    availability = page(AvailabilityPage)
    before = availability.open().available_seats(train.plain_number, train.travel_date, "second_ac")
    passengers = [{"name": "Seat One", "age": 30, "gender": "M"}, {"name": "Seat Two", "age": 28, "gender": "F"}]
    booking = user_api.book(train, passengers, ticket_class="second_ac")
    assert booking.get("success"), booking
    cleanup_pnrs.append(booking["pnr"])
    after = availability.open().available_seats(train.plain_number, train.travel_date, "second_ac")
    assert before - after == len(passengers)


@pytest.mark.xfail(raises=AssertionError, reason="passenger-list.html renders passenger.pnr / passenger.name, but the procedure "
                          "returns pnr_number / passenger_name, so both columns show 'undefined'")
def test_passenger_list_shows_pnr_and_name(page, booked_ticket):
    train = booked_ticket["train"]
    rows = page(PassengerListPage).open().search(train.plain_number, train.travel_date).rows()
    assert any(row["pnr"] == booked_ticket["pnr"] and row["name"] == "Asha Verma" for row in rows)


@pytest.mark.xfail(raises=AssertionError, reason="index.html renders train.duration, which search_train_by_station2 never returns")
def test_search_results_show_journey_duration(page, cfg, train):
    search = page(SearchPage).open().search(cfg.source_station, cfg.destination_station, cfg.travel_date)
    card = search.card_for(train.plain_number, train.display_date)
    assert card.duration and card.duration != "undefined"


@pytest.mark.xfail(raises=AssertionError, reason="register.html writes errors into #errorText, which does not exist on the page, "
                          "so a TypeError is thrown and no error is ever shown")
@pytest.mark.parametrize("scenario", ["password-mismatch", "duplicate-email"])
def test_registration_errors_are_shown(page, test_user, scenario):
    register = page(RegisterPage).open()
    if scenario == "password-mismatch":
        register.fill(new_user("mismatch"), confirm_password="Different#123")
    else:
        duplicate = new_user("duplicate")
        duplicate.email_id = test_user.email_id
        register.fill(duplicate)
    register.submit()
    assert register.becomes_visible(RegisterPage.ERROR, timeout=5), "No error message was shown"
    assert register.error_visible_with_text()
