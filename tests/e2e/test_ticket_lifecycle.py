import pytest

from pages import PassengerListPage, PnrStatusPage, TicketPage


@pytest.mark.smoke
def test_pnr_status_shows_confirmed_booking(page, booked_ticket):
    train = booked_ticket["train"]
    status = page(PnrStatusPage).open().check(booked_ticket["pnr"])
    assert status.shows_result(), status.error_text()
    assert status.text(PnrStatusPage.STATUS) == "CONFIRMED"
    assert status.text(PnrStatusPage.TRAIN_NUMBER).strip("'\"") == train.plain_number
    assert status.text(PnrStatusPage.FROM) == train.source_code
    assert status.text(PnrStatusPage.TO) == train.destination_code
    assert status.text(PnrStatusPage.CLASS) == "Sleeper (SL)"
    assert status.text(PnrStatusPage.PASSENGER_COUNT) == "1"


def test_pnr_status_for_unknown_pnr(page):
    status = page(PnrStatusPage).open().check("1000000001")
    assert not status.shows_result()
    assert status.error_text() == "PNR not found"


def test_pnr_status_requires_a_pnr(page):
    status = page(PnrStatusPage).open().check("")
    assert status.error_text() == "Please enter a PNR number"


def test_ticket_page_offers_login_to_guests_instead_of_cancel(page, booked_ticket):
    ticket = page(TicketPage).open_pnr(booked_ticket["pnr"])
    assert ticket.shows_ticket()
    assert not ticket.can_cancel()
    assert ticket.is_visible(TicketPage.LOGIN_TO_CANCEL)


def test_ticket_page_for_unknown_pnr_shows_error(page):
    ticket = page(TicketPage).open_pnr("1000000001")
    assert not ticket.shows_ticket()
    assert ticket.error_text() == "Ticket not found"


def test_passenger_appears_on_train_passenger_list(page, booked_ticket):
    train = booked_ticket["train"]
    listing = page(PassengerListPage).open().search(train.plain_number, train.travel_date)
    rows = listing.rows()
    assert rows, "Expected the booked passenger on the list"
    assert any(row["age"] == "31" and row["gender"] == "F" and row["status"] == "CONFIRMED" for row in rows)


def test_logged_in_user_cancels_ticket(page, booked_ticket, logged_in):
    pnr = booked_ticket["pnr"]
    ticket = page(TicketPage).open_pnr(pnr)
    assert ticket.can_cancel()

    assert ticket.cancel() == "Ticket cancelled successfully"
    ticket.wait_until_loaded()
    assert ticket.error_text() == "Ticket not found"

    status = page(PnrStatusPage).open().check(pnr)
    assert status.error_text() == "PNR not found"


def test_dismissing_cancel_confirmation_keeps_ticket(page, booked_ticket, logged_in):
    ticket = page(TicketPage).open_pnr(booked_ticket["pnr"])
    ticket.click(TicketPage.CANCEL)
    ticket.wait_for_alert().dismiss()

    ticket = page(TicketPage).open_pnr(booked_ticket["pnr"])
    assert ticket.shows_ticket()
    assert ticket.field(TicketPage.STATUS) == "CONFIRMED"
