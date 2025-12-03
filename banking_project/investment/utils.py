from decimal import Decimal, getcontext
getcontext().prec = 28
from datetime import timedelta
import random
from django.utils import timezone

getcontext().prec = 28

def calculate_mutual_fund_maturity(investment_type: str, amount: Decimal, annual_return_percent: Decimal, duration_years: Decimal, frequency: str = "monthly"):
    """
    Returns Decimal expected maturity value.

    - Lump Sum: FV = P * (1 + r)^n
        r = annual_return_percent/100
        n = duration_years

    - SIP (assume contributions at end of each period = ordinary annuity):
        For monthly SIP:
            i = r / 12
            n = years * 12
            FV = P * [ ((1+i)^n - 1) / i ]
        (This uses ordinary annuity assumption - payments at end of each period.)
    """
    r = Decimal(annual_return_percent) / Decimal(100)
    amount = Decimal(amount)
    years = Decimal(duration_years)

    if investment_type == "lumpsum":
        # FV = P*(1+r)^n
        fv = amount * ((Decimal(1) + r) ** years)
        return fv.quantize(Decimal("0.01"))

    elif investment_type == "sip":
        # For now, support monthly only.
        if frequency.lower().startswith("m"):
            periods_per_year = Decimal(12)
        elif frequency.lower().startswith("q"):
            periods_per_year = Decimal(4)
        else:
            periods_per_year = Decimal(12)

        i = r / periods_per_year
        n = years * periods_per_year
        if i == 0:
            fv = amount * n
        else:
            fv = amount * (((Decimal(1) + i) ** n - Decimal(1)) / i)
        # (Using ordinary annuity)
        return fv.quantize(Decimal("0.01"))

    else:
        raise ValueError("Unknown investment_type")
    


    # Example simple interest-rate table (tenure in years -> annual interest %)
# You can replace with DB model and more complex business rules.
RATE_TABLE = {
    # tenure_years_min: (max_years, rate_on_maturity, rate_monthly, rate_quarterly)
    (0.0, 1.0): {"on_maturity": Decimal("7.20"), "monthly": Decimal("6.80"), "quarterly": Decimal("6.90")},
    (1.0, 3.0): {"on_maturity": Decimal("7.50"), "monthly": Decimal("7.00"), "quarterly": Decimal("7.10")},
    (3.0, 5.0): {"on_maturity": Decimal("7.75"), "monthly": Decimal("7.25"), "quarterly": Decimal("7.35")},
    (5.0, 100.0): {"on_maturity": Decimal("8.00"), "monthly": Decimal("7.50"), "quarterly": Decimal("7.60")},
}

def lookup_interest_rate(tenure_years: Decimal, payout: str) -> Decimal:
    t = float(tenure_years)
    for (min_y, max_y), payload in RATE_TABLE.items():
        if min_y <= t <= max_y:
            return payload.get(payout)
    # fallback
    return Decimal("7.00")

def calculate_fd_maturity(amount: Decimal, annual_percent: Decimal, tenure_years: Decimal, payout: str) -> Decimal:
    """
    For 'on_maturity' assume compounding annually (P*(1 + r)^n).
    For periodic payouts (monthly/quarterly) we compute approximate effective maturity
    by not compounding the payout into principal (interest paid out). The UI shows
    maturity value similar to on-maturity; to keep simple:
     - on_maturity: compound annually
     - monthly / quarterly: approximate compound with corresponding periods
    """
    from decimal import Decimal, getcontext
    getcontext().prec = 28
    P = Decimal(amount)
    r = Decimal(annual_percent) / Decimal(100)
    n = Decimal(tenure_years)

    if payout == "on_maturity":
        # compound annually for n years
        return (P * ( (Decimal(1) + r) ** n )).quantize(Decimal("0.01"))
    elif payout == "monthly":
        periods = Decimal(12) * n
        periodic_r = r / Decimal(12)
        # compound monthly
        return (P * ((Decimal(1) + periodic_r) ** periods)).quantize(Decimal("0.01"))
    elif payout == "quarterly":
        periods = Decimal(4) * n
        periodic_r = r / Decimal(4)
        return (P * ((Decimal(1) + periodic_r) ** periods)).quantize(Decimal("0.01"))
    else:
        return (P * ((Decimal(1) + r) ** n)).quantize(Decimal("0.01"))
    
# -------------------GOVERNMENT BONDS--------------------------------------------------

def yearly_sip_fv(yearly_amount: Decimal, r: Decimal, years: Decimal):
    # ordinary annuity with yearly contributions at period end
    if years == 0:
        return Decimal(0)
    n = int(years)
    if r == 0:
        return yearly_amount * n
    fv = yearly_amount * (((Decimal(1) + r) ** n - Decimal(1)) / r)
    return fv

def compound_annually(P: Decimal, annual_r: Decimal, n_years: Decimal):
    return (P * ((Decimal(1) + annual_r) ** n_years))

def calc_maturity_for_scheme(scheme_key: str,
                             contribution_amount: Decimal,
                             contribution_freq: str,
                             duration_years: Decimal,
                             chosen_interest: Decimal = None,
                             scheme_defaults: dict = None) -> dict:
    """
    Returns dict: { expected_maturity_value, total_contribution, maturity_date }
    scheme_defaults is a dict from GovernmentScheme instance: default_interest_rate, default_maturity_years
    """
    r = None
    if chosen_interest is not None:
        r = Decimal(chosen_interest) / Decimal(100)
    elif scheme_defaults and scheme_defaults.get("default_interest_rate") is not None:
        r = Decimal(scheme_defaults["default_interest_rate"]) / Decimal(100)
    else:
        r = Decimal("0.07")  # fallback 7%

    P = Decimal(contribution_amount)
    years = Decimal(duration_years) if duration_years is not None else Decimal(scheme_defaults.get("default_maturity_years", 0))

    total_contribution = None
    maturity_value = None

    if scheme_key == "ppf":
        # PPF typical: yearly contribution (you used yearly in UI sample)
        if contribution_freq.lower().startswith("m"):
            # user passed monthly amount -> convert to yearly
            yearly = P * Decimal(12)
        else:
            yearly = P
        total_contribution = yearly * years
        # We treat PPF as annual contributions compounded annually
        # compute future value of yearly annuity (ordinary)
        if r == 0:
            maturity_value = yearly * years
        else:
            maturity_value = yearly * (((Decimal(1) + r) ** years - Decimal(1)) / r)
    elif scheme_key == "ssy":
        # SSY uses yearly contributions; assume yearly input
        if contribution_freq.lower().startswith("m"):
            yearly = P * Decimal(12)
        else:
            yearly = P
        total_contribution = yearly * years
        if r == 0:
            maturity_value = yearly * years
        else:
            maturity_value = yearly * (((Decimal(1) + r) ** years - Decimal(1)) / r)
    elif scheme_key == "rbi_floating":
        # Many govt floating bonds are lump-sum with fixed tenure (e.g., 7 years) and interest is coupon-based.
        # If user provides 'contribution' as lump sum, we compound annually
        total_contribution = P
        maturity_value = compound_annually(P, r, years)
    elif scheme_key == "nps":
        # NPS is market-linked — if chosen_interest provided, use it as approximation using compound annually
        total_contribution = P * (years if contribution_freq.lower().startswith("y") else Decimal(12) * years if contribution_freq.lower().startswith("m") else P)
        # If user contributes monthly, assumed P is monthly; compute FV as monthly SIP using monthly rate approx
        if contribution_freq.lower().startswith("m"):
            monthly_r = r / Decimal(12)
            n = int(years * Decimal(12))
            if monthly_r == 0:
                maturity_value = P * n
            else:
                maturity_value = P * (((Decimal(1) + monthly_r) ** n - Decimal(1)) / monthly_r)
        else:
            maturity_value = compound_annually(P, r, years)
    else:
        # fallback: treat as lump-sum compound annually
        total_contribution = P if contribution_freq.lower().startswith("l") else P * years
        maturity_value = compound_annually(total_contribution, r, years)

    # approx maturity date (today + years)
    from datetime import date
    maturity_date = date.today().replace(year=date.today().year + int(years)) if years > 0 else None

    return {
        "expected_maturity_value": maturity_value.quantize(Decimal("0.01")) if maturity_value is not None else None,
        "total_contribution": (total_contribution.quantize(Decimal("0.01")) if isinstance(total_contribution, Decimal) else Decimal(total_contribution)),
        "maturity_date": maturity_date
    }


def generate_transaction_id(prefix="TXN"):
    # e.g. TXN20251201-4829
    ts = timezone.now().strftime("%Y%m%d%H%M%S")
    rand = random.randint(1000, 9999)
    return f"{prefix}{ts}{rand}"
