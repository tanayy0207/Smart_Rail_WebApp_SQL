import os
from dataclasses import dataclass, field
from datetime import date, timedelta


def _default_travel_date() -> str:
    # The update_train_inventory_daily event opens seats 30 days ahead, so that
    # date is the one most likely to have inventory on a fresh database.
    return (date.today() + timedelta(days=30)).isoformat()


@dataclass(frozen=True)
class Settings:
    base_url: str = field(default_factory=lambda: os.getenv("BASE_URL", "http://localhost:3000").rstrip("/"))
    headless: bool = field(default_factory=lambda: os.getenv("HEADLESS", "1") != "0")
    step_delay: float = field(default_factory=lambda: float(os.getenv("STEP_DELAY", "0")))
    timeout: float = field(default_factory=lambda: float(os.getenv("WAIT_TIMEOUT", "10")))
    source_station: str = field(default_factory=lambda: os.getenv("SOURCE_STATION", "New Delhi"))
    destination_station: str = field(default_factory=lambda: os.getenv("DESTINATION_STATION", "Mumbai"))
    travel_date: str = field(default_factory=lambda: os.getenv("TRAVEL_DATE") or _default_travel_date())
    train_number: str = field(default_factory=lambda: os.getenv("TRAIN_NUMBER", ""))
    schedule_train_number: str = field(default_factory=lambda: os.getenv("SCHEDULE_TRAIN_NUMBER", "12951"))


settings = Settings()
