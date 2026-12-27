"""Project test data. Override demo credentials with environment variables."""
import os


class Config:
    # Set TUTORIALSNINJA_EMAIL and TUTORIALSNINJA_PASSWORD in your shell
    # when the public demo account credentials change.
    email = os.getenv("TUTORIALSNINJA_EMAIL", "pavanol@abc.com")
    password = os.getenv("TUTORIALSNINJA_PASSWORD", "test@123")

    invalid_email = os.getenv("TUTORIALSNINJA_INVALID_EMAIL", "invalid-user@example.com")
    invalid_password = os.getenv("TUTORIALSNINJA_INVALID_PASSWORD", "WrongPassword123!")

    product_name = "MacBook"
    product_quantity = "1"
    total_price = "$602.00"
