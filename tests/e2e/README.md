# Smart Rail – Selenium end-to-end tests

Browser tests for the Smart Rail reservation app, written with **Python, Selenium WebDriver and pytest** using the Page Object Model. Every check drives real Chrome against the running app; a small HTTP helper is used only to create test users and fixture tickets and to clean them up afterwards.

## What is covered

| Area | File | Checks |
| --- | --- | --- |
| Train search | `test_search.py` | results for a route, partial station names, date ordering, empty state, *Book Now* hand-off |
| Accounts | `test_auth.py` | registration, login, bad credentials, required fields |
| Fare calculation | `test_fare_calculation.py` | fare per class, senior/student/differently-abled concessions, multi-passenger totals, 6-passenger limit |
| Booking | `test_booking_flow.py` | guest login prompt, full search → book → e-ticket flow, form validation |
| Ticket lifecycle | `test_ticket_lifecycle.py` | PNR status, ticket page, passenger list, cancellation with confirm dialog |
| Schedule & seats | `test_schedule_and_availability.py` | train schedule, seat availability per class, seats reserved on booking and released on cancellation |
| Known defects | `test_known_defects.py` | bugs found while writing the suite, kept as strict `xfail` (see below) |

Each test that books a ticket cancels it again in teardown, so runs do not leave tickets behind.

## Running

1. Build the database and start the app. `setup_db.sh` loads `mini_project_dump.sql` and `QUERY_final.sql`, adds the `password` column the login feature uses, opens seat inventory 30 days ahead, and checks that all 9 procedures, 3 triggers and the event exist. It reads the same `DB_*` variables as `server.js`:

   ```bash
   export DB_HOST=127.0.0.1 DB_PORT=3306 DB_USER=root DB_PASSWORD=... DB_NAME=smart_rail DB_SSL=false
   bash tests/e2e/setup_db.sh
   node server.js
   ```

2. Install the test dependencies (Chrome must be installed; Selenium Manager downloads the matching driver):

   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r tests/e2e/requirements.txt
   ```

3. Run the suite:

   ```bash
   pytest tests/e2e                 # everything, headless
   pytest tests/e2e -m smoke        # quick smoke subset
   HEADLESS=0 STEP_DELAY=0.5 pytest tests/e2e/test_booking_flow.py   # watch it in a visible browser
   ```

Screenshots of failing tests are saved to `tests/e2e/reports/`.

### Continuous integration

`.github/workflows/e2e-tests.yml` runs the whole suite on every push to `main` and every pull request: it starts MySQL 8 as a service, builds the database with `setup_db.sh`, starts the app, and runs pytest in headless Chrome. The JUnit report and any failure screenshots are uploaded as the `e2e-report` artifact.

### Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `BASE_URL` | `http://localhost:3000` | where the app runs |
| `HEADLESS` | `1` | `0` opens a visible Chrome window |
| `STEP_DELAY` | `0` | seconds to pause after each action (for demos) |
| `SOURCE_STATION` / `DESTINATION_STATION` | `New Delhi` / `Mumbai` | route used for search and booking |
| `TRAVEL_DATE` | today + 30 days | journey date (must have seat inventory) |
| `TRAIN_NUMBER` | first train on the route with seats | pin a specific train |
| `SCHEDULE_TRAIN_NUMBER` | `12951` | train used for the schedule test |

## Known defects

These tests assert the correct behaviour and are marked `xfail(strict=True)`. They report **XFAIL** while the bug exists; once a bug is fixed the test passes, the run fails with **XPASS**, and the marker should be removed.

| Test | Defect |
| --- | --- |
| `test_invalid_payment_does_not_book_ticket` | `booking.html` has two submit listeners; the payment check returns early but the booking listener still runs, so a ticket is booked with an invalid payment. |
| `test_ticket_fare_matches_fare_shown_at_booking` | `/book-ticket` saves a flat ₹500 per passenger instead of the class and concession fare shown to the user. |
| `test_fare_updates_after_removing_a_passenger` | Removing a passenger renumbers the headings but not the input ids, so `updateFare()` throws and the total is stale (later passengers are also skipped on submit). |
| `test_multi_passenger_booking_reserves_one_seat_per_passenger` | `after_ticket_insert` reserves one seat per ticket, while `cancel_ticket` releases one per passenger. |
| `test_passenger_list_shows_pnr_and_name` | `passenger-list.html` reads `pnr`/`name`, but the procedure returns `pnr_number`/`passenger_name`. |
| `test_search_results_show_journey_duration` | Search cards render `train.duration`, which the search procedure never returns. |
| `test_registration_errors_are_shown` | `register.html` writes to a missing `#errorText` element, so mismatched passwords and duplicate emails show no message. |
