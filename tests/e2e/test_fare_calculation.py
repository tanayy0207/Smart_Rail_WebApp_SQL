import pytest

from pages import BookingPage

CLASS_FARES = {
    "sleeper": 500,
    "third_ac": 1000,
    "second_ac": 1500,
    "first_ac": 2500,
    "general": 250,
}

CONCESSIONS = {
    "senior_citizen": 0.4,
    "student": 0.3,
    "differently_abled": 0.5,
}


@pytest.fixture
def booking(page, train):
    return page(BookingPage).open_for(train)


def test_booking_page_starts_with_one_passenger_in_sleeper(booking):
    assert booking.passenger_count() == 1
    assert booking.base_fare() == CLASS_FARES["sleeper"]
    assert booking.total_fare() == CLASS_FARES["sleeper"]


@pytest.mark.parametrize("travel_class, fare", CLASS_FARES.items())
def test_fare_follows_selected_class(booking, travel_class, fare):
    booking.choose_class(travel_class)
    assert booking.base_fare() == fare
    assert booking.total_fare() == fare


@pytest.mark.parametrize("concession, discount", CONCESSIONS.items())
def test_concession_discount_is_applied(booking, concession, discount):
    booking.choose_class("third_ac")
    booking.set_concession(1, concession)
    assert booking.base_fare() == 1000
    assert booking.total_fare() == pytest.approx(1000 * (1 - discount))
    rows = booking.concession_rows()
    assert len(rows) == 1 and f"{1000 * discount:.2f}" in rows[0]


def test_total_combines_passengers_and_concessions(booking):
    booking.choose_class("second_ac")
    booking.add_passenger()
    booking.add_passenger()
    booking.set_concession(2, "senior_citizen")
    booking.set_concession(3, "student")
    assert booking.passenger_count() == 3
    assert booking.base_fare() == 4500
    assert booking.total_fare() == pytest.approx(1500 + 1500 * 0.6 + 1500 * 0.7)


def test_removing_a_passenger_renumbers_headings(booking):
    booking.add_passenger()
    booking.add_passenger()
    assert booking.total_fare() == 1500
    booking.remove_passenger(2)
    assert booking.passenger_count() == 2
    assert booking.passenger_headings() == ["Passenger 1", "Passenger 2"]


def test_at_most_six_passengers_per_booking(booking):
    for _ in range(5):
        booking.add_passenger()
    assert booking.passenger_count() == 6
    booking.click(BookingPage.ADD_PASSENGER)
    alert = booking.wait_for_alert()
    assert alert.text == "Maximum 6 passengers allowed per booking"
    alert.accept()
    assert booking.passenger_count() == 6
    assert booking.total_fare() == 6 * CLASS_FARES["sleeper"]
