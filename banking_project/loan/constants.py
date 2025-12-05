# loan/constants.py
from decimal import Decimal
LOAN_TYPES = (
    ("home", "Home Loan"),
    ("personal", "Personal Loan"),
    ("car", "Car Loan"),
    ("credit_card", "Credit Card Loan"),
)

# Universal limits (based fully on your requirement)
GLOBAL_LOAN_MIN = Decimal("0")               # Allow 0 also
GLOBAL_LOAN_MAX = Decimal("50000000")        # 5 Crore

GLOBAL_INTEREST_MIN = Decimal("0.0")         # 0%
GLOBAL_INTEREST_MAX = Decimal("11.0")        # 11%

GLOBAL_TENURE_MIN = Decimal("1")             # 1 Year
GLOBAL_TENURE_MAX = Decimal("30")            # 30 Years