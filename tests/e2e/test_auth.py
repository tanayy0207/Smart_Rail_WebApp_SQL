import pytest

from api import new_user
from pages import LoginPage, RegisterPage


def test_new_user_can_register_and_then_log_in(page, cfg):
    user = new_user("register")
    register = page(RegisterPage).open()
    register.fill(user).submit()
    assert register.wait.until(lambda d: d.find_element(*RegisterPage.SUCCESS).is_displayed())
    register.wait.until(lambda d: d.current_url.rstrip("/") == cfg.base_url)

    login = page(LoginPage).open().login(user.email_id, user.password)
    assert login.succeeded()
    assert login.is_logged_in()


@pytest.mark.smoke
def test_registered_user_can_log_in(page, test_user, cfg):
    login = page(LoginPage).open().login(test_user.email_id, test_user.password)
    assert login.succeeded()
    assert "Login successful" in login.text(LoginPage.SUCCESS)
    login.wait.until(lambda d: d.current_url.rstrip("/") == cfg.base_url)
    assert login.is_logged_in()


@pytest.mark.parametrize("email_suffix, password", [
    ("", "definitely-wrong-password"),
    ("missing.", "Passw0rd!23"),
], ids=["wrong-password", "unknown-email"])
def test_login_rejects_bad_credentials(page, test_user, email_suffix, password):
    login = page(LoginPage).open().login(email_suffix + test_user.email_id, password)
    assert not login.succeeded()
    assert login.error_text() == "Invalid credentials"
    assert not login.is_logged_in()


def test_register_form_requires_all_fields(page):
    register = page(RegisterPage).open()
    register.submit()
    assert "/register.html" in register.driver.current_url
    invalid = register.run_js("return document.querySelectorAll('#registrationForm :invalid').length")
    assert invalid >= 6
