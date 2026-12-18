"""Thin HTTP client used only for test setup and teardown.

The behaviour under test is always exercised through the browser; this client
just creates users, books fixture tickets and cleans them up quickly.
"""
import random
import time
from dataclasses import dataclass
from datetime import datetime

import requests


@dataclass
class Train:
    number: str  # As stored in the database, including the surrounding quotes, e.g. "'12952'"
    name: str
    source_code: str
    source_name: str
    destination_code: str
    destination_name: str
    travel_date: str  # YYYY-MM-DD

    @property
    def plain_number(self) -> str:
        return self.number.strip("'\"")

    @property
    def display_date(self) -> str:
        return datetime.strptime(self.travel_date, "%Y-%m-%d").strftime("%d/%m/%Y")


@dataclass
class User:
    user_name: str
    email_id: str
    password: str
    phone_number: str
    age: int = 24
    gender: str = "M"


def new_user(prefix: str = "selenium") -> User:
    stamp = f"{int(time.time() * 1000)}{random.randint(100, 999)}"
    return User(
        user_name="Selenium Tester",
        email_id=f"{prefix}.{stamp}@example.com",
        password="Passw0rd!23",
        phone_number="9" + "".join(random.choices("0123456789", k=9)),
    )


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.http = requests.Session()

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def register(self, user: User) -> dict:
        response = self.http.post(self._url("/insert_user"), json={
            "user_name": user.user_name,
            "age": user.age,
            "gender": user.gender,
            "phone_number": user.phone_number,
            "email_id": user.email_id,
            "password": user.password,
        }, timeout=15)
        return response.json()

    def login(self, user: User) -> dict:
        response = self.http.post(self._url("/login"), json={
            "email_id": user.email_id,
            "password": user.password,
        }, timeout=15)
        return response.json()

    def search(self, source: str, destination: str, travel_date: str) -> list[dict]:
        response = self.http.post(self._url("/search-trains"), json={
            "sourceStation": source,
            "destinationStation": destination,
            "travelDate": travel_date,
        }, timeout=30)
        response.raise_for_status()
        return response.json()

    def availability(self, train_number: str, travel_date: str, ticket_class: str) -> int | None:
        response = self.http.get(self._url("/check-availability"), params={
            "train_number": train_number.strip("'\""),
            "travel_date": travel_date,
            "class": ticket_class,
        }, timeout=15)
        data = response.json()
        return data.get("available_seats") if data.get("success") else None

    def book(self, train: Train, passengers: list[dict], ticket_class: str = "sleeper") -> dict:
        response = self.http.post(self._url("/book-ticket"), json={
            "train_number": train.number,
            "source_station": train.source_code,
            "destination_station": train.destination_code,
            "travel_date": train.travel_date,
            "ticket_class": ticket_class,
            "passengers": passengers,
            "ticket_type": "online",
            "payment_mode": "online",
        }, timeout=15)
        return response.json()

    def cancel(self, pnr: str) -> dict:
        response = self.http.post(self._url("/cancel-ticket"), json={"pnr": pnr}, timeout=15)
        return response.json()

    def ticket(self, pnr: str) -> dict:
        return self.http.get(self._url("/ticket-details"), params={"pnr": pnr}, timeout=15).json()
