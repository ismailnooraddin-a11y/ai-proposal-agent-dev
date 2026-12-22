from decimal import Decimal
from openpyxl import load_workbook

SERVICES = (
    "GDS-01", "GDS-02", "GDS-03",
    "GDS-04", "GDS-05", "GDS-06"
)

UNKNOWN = "[INPUT REQUIRED]"


def load_rates(path):
    workbook = load_workbook(path, data_only=True)
    sheet = workbook["Rate Card"]
    rates = {}

    for row in sheet.iter_rows(min_row=4, values_only=True):
        service_id, description, unit, rate, basis, status = row[:6]

        if service_id not in SERVICES:
            continue

        if service_id in rates:
            raise ValueError(f"Duplicate service: {service_id}")

        if status != "Demo approved":
            raise ValueError(f"Unapproved rate: {service_id}")

        amount = Decimal(str(rate))

        if not amount.is_finite() or amount < 0:
            raise ValueError(f"Invalid rate: {service_id}")

        rates[service_id] = amount

    workbook.close()

    missing = set(SERVICES) - rates.keys()

    if missing:
        raise ValueError(f"Missing rates: {sorted(missing)}")

    return rates


def calculate_pricing(rate_card, quantities, scope_gap=True):
    rates = load_rates(rate_card)
    values = {}
    subtotal = Decimal("0")
    incomplete = scope_gap

    if set(quantities) != set(SERVICES):
        raise ValueError("Expected quantities for all six GDS services.")

    for service_id in SERVICES:
        rate = rates[service_id]
        qty = quantities[service_id]

        values[f"RATE_{service_id}"] = f"{rate:,.2f}"

        if qty is None:
            values[f"QTY_{service_id}"] = UNKNOWN
            values[f"TOTAL_{service_id}"] = UNKNOWN
            incomplete = True

        else:
            if type(qty) is not int or qty < 0:
                raise ValueError(f"Invalid quantity: {service_id}")

            total = rate * qty
            subtotal += total

            values[f"QTY_{service_id}"] = str(qty)
            values[f"TOTAL_{service_id}"] = f"{total:,.2f}"

    values["CONFIRMED_SUBTOTAL"] = f"EUR {subtotal:,.2f}"

    values["GRAND_TOTAL"] = (
        UNKNOWN if incomplete else f"EUR {subtotal:,.2f}"
    )

    return values
