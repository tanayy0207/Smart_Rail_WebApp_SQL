import pytest

from pages import AvailabilityPage, SchedulePage


@pytest.mark.smoke
def test_train_schedule_lists_every_stop(page, cfg):
    schedule = page(SchedulePage).open().lookup(cfg.schedule_train_number)
    assert schedule.shows_schedule(), schedule.error_text()
    assert schedule.text(SchedulePage.TRAIN_NUMBER_DISPLAY) == cfg.schedule_train_number
    assert schedule.text(SchedulePage.TRAIN_NAME)
    assert schedule.text(SchedulePage.RUNS_ON)

    rows = schedule.rows()
    assert len(rows) >= 2
    distances = [int(row[3]) for row in rows]
    assert distances[0] == 0
    assert distances == sorted(distances), "Distance should grow along the route"


def test_train_schedule_for_unknown_train(page):
    schedule = page(SchedulePage).open().lookup("99999")
    assert not schedule.shows_schedule()
    assert schedule.error_text() == "Train not found"


@pytest.mark.parametrize("ticket_class", ["sleeper", "third_ac", "second_ac", "first_ac", "general"])
def test_seat_availability_for_each_class(page, train, ticket_class):
    seats = page(AvailabilityPage).open().available_seats(train.plain_number, train.travel_date, ticket_class)
    assert seats >= 0


def test_seat_availability_without_inventory(page, train):
    text = page(AvailabilityPage).open().check(train.plain_number, "2030-01-01", "sleeper")
    assert "No inventory record found for this train and date" in text


def test_booking_reduces_and_cancellation_restores_seats(page, train, user_api, cleanup_pnrs):
    availability = page(AvailabilityPage)
    before = availability.open().available_seats(train.plain_number, train.travel_date, "first_ac")

    booking = user_api.book(train, [{"name": "Dev Malhotra", "age": 45, "gender": "M"}], ticket_class="first_ac")
    assert booking.get("success"), booking
    cleanup_pnrs.append(booking["pnr"])
    after_booking = availability.open().available_seats(train.plain_number, train.travel_date, "first_ac")

    assert user_api.cancel(booking["pnr"]).get("success")
    after_cancel = availability.open().available_seats(train.plain_number, train.travel_date, "first_ac")

    assert after_booking == before - 1
    assert after_cancel == before
