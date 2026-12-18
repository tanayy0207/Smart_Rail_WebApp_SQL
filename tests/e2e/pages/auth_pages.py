from .base_page import BasePage, By


class LoginPage(BasePage):
    path = "/login.html"

    EMAIL = (By.ID, "email_id")
    PASSWORD = (By.ID, "password")
    SUBMIT = (By.CSS_SELECTOR, "#loginForm button[type='submit']")
    SUCCESS = (By.ID, "successMessage")
    ERROR = (By.ID, "errorMessage")
    ERROR_TEXT = (By.ID, "errorText")

    def login(self, email: str, password: str):
        self.type(self.EMAIL, email)
        self.type(self.PASSWORD, password)
        self.click(self.SUBMIT)
        self.wait.until(lambda d: d.find_element(*self.SUCCESS).is_displayed()
                        or d.find_element(*self.ERROR).is_displayed())
        self._pause()
        return self

    def succeeded(self) -> bool:
        return self.is_visible(self.SUCCESS)

    def error_text(self) -> str:
        return self.text(self.ERROR_TEXT) if self.is_visible(self.ERROR) else ""


class RegisterPage(BasePage):
    path = "/register.html"

    NAME = (By.ID, "user_name")
    AGE = (By.ID, "age")
    GENDER = (By.ID, "gender")
    PHONE = (By.ID, "phone_number")
    EMAIL = (By.ID, "email_id")
    PASSWORD = (By.ID, "password")
    CONFIRM = (By.ID, "confirmPassword")
    SUBMIT = (By.CSS_SELECTOR, "#registrationForm button[type='submit']")
    SUCCESS = (By.ID, "successMessage")
    ERROR = (By.ID, "errorMessage")

    def fill(self, user, confirm_password: str | None = None):
        self.type(self.NAME, user.user_name)
        self.type(self.AGE, str(user.age))
        self.select(self.GENDER, user.gender)
        self.type(self.PHONE, user.phone_number)
        self.type(self.EMAIL, user.email_id)
        self.type(self.PASSWORD, user.password)
        self.type(self.CONFIRM, confirm_password if confirm_password is not None else user.password)
        return self

    def submit(self):
        self.click(self.SUBMIT)

    def error_visible_with_text(self) -> bool:
        return self.is_visible(self.ERROR) and self.text(self.ERROR) != ""
