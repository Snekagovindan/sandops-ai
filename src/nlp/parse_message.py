"""Rule-based parsing of staff text messages into a structured entry.

Branch staff often send short messages instead of a notebook photo, in
English or Tamil written in English letters (Tanglish), for example:
    "TN54AB29** 0.8 L 3840 paid"
    "vehicle vandhuchu 1.7 unit P sand pending"
    "TN09U04** 1.70 local sand amount kuduthutanga"
This module uses simple keyword lists (English + Tanglish) and
regular expressions to pull out
vehicle number, quantity, product, amount and paid/pending status.
Missing fields are reported so a person can confirm before saving.

Run examples:  python src/nlp/parse_message.py
"""
import re

PRICES = {"P": 5900, "M": 5300, "L": 4800}
VEHICLE = re.compile(r"\bTN\s?\d{2}\s?[A-Z]{0,2}\s?(?:\d{2}\*{2}|\d{4})", re.I)
# keyword -> product code (longest phrases first so "local" wins over "m sand")
PRODUCT_KEYWORDS = [
    ("local m sand", "L"), ("local sand", "L"), ("l sand", "L"), ("local", "L"),
    ("p sand", "P"), ("psand", "P"), ("p-sand", "P"),
    ("m sand", "M"), ("msand", "M"), ("m-sand", "M"),
]
PAID_WORDS = ["paid", "kuduthutanga", "kuduthachu", "kuduthar", "amount vandhuchu",
              "cash vandhuchu", "settled", "clear", "pay pannitar", "pay pannitanga"]
PENDING_WORDS = ["pending", "kudukala", "kudukaala", "not paid", "balance",
                 "later", "apram", "naalaikku", "nalaikku", "due"]


def parse_message(text):
    """Return a structured entry dict from one staff message."""
    low = " " + text.lower().strip() + " "
    entry = {"raw_message": text, "vehicle_number": None, "quantity_units": None,
             "product_code": None, "amount_paid": None, "payment_status": None}

    m = VEHICLE.search(text)
    if m:
        entry["vehicle_number"] = m.group(0).replace(" ", "").upper()
        low = low.replace(m.group(0).lower(), " ")

    for phrase, code in PRODUCT_KEYWORDS:
        if phrase in low:
            entry["product_code"] = code; break
    if entry["product_code"] is None:  # single-letter code, e.g. "0.8 L"
        m = re.search(r"\b([PLM])\b", text)
        if m: entry["product_code"] = m.group(1)

    if any(w in low for w in PENDING_WORDS):
        entry["payment_status"] = "pending"
    elif any(w in low for w in PAID_WORDS):
        entry["payment_status"] = "paid"

    # numbers: quantity is the small decimal (<10); amount is the large one
    for num in re.findall(r"\d+(?:\.\d+)?", low):
        val = float(num)
        if val < 10 and entry["quantity_units"] is None:
            entry["quantity_units"] = val
        elif val >= 100 and entry["amount_paid"] is None:
            entry["amount_paid"] = val

    if entry["payment_status"] is None and entry["amount_paid"] is not None:
        entry["payment_status"] = "paid"
    if entry["payment_status"] == "pending":
        entry["amount_paid"] = None
    if (entry["amount_paid"] is None and entry["payment_status"] == "paid"
            and entry["product_code"] in PRICES and entry["quantity_units"]):
        entry["amount_paid"] = round(PRICES[entry["product_code"]] * entry["quantity_units"], 2)
    entry["missing_fields"] = [k for k in ("vehicle_number", "quantity_units",
                                           "product_code", "payment_status") if entry[k] is None]
    entry["needs_review"] = bool(entry["missing_fields"])
    return entry


EXAMPLES = [
    "TN54AB29** 0.8 L 3840 paid",
    "vehicle vandhuchu 1.7 unit P sand pending",
    "TN09U04** 1.70 local sand amount kuduthutanga",
    "TN55W18** 1.7 p-sand 10000",
    "TN54AA16** 0.80 P amount kudukala, naalaikku kudupanga",
]

if __name__ == "__main__":
    for msg in EXAMPLES:
        print(msg, "->", parse_message(msg))
