import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nlp.parse_message import parse_message

def test_paid_message():
    e = parse_message("TN54AB29** 0.8 L 3840 paid")
    assert e["vehicle_number"] == "TN54AB29**" and e["quantity_units"] == 0.8
    assert e["product_code"] == "L" and e["amount_paid"] == 3840
    assert e["payment_status"] == "paid" and not e["needs_review"]

def test_tanglish_pending():
    e = parse_message("vehicle vandhuchu 1.7 unit P sand pending")
    assert e["product_code"] == "P" and e["quantity_units"] == 1.7
    assert e["payment_status"] == "pending" and e["amount_paid"] is None
    assert "vehicle_number" in e["missing_fields"]

def test_tanglish_paid_amount_from_formula():
    e = parse_message("TN09U04** 1.70 local sand amount kuduthutanga")
    assert e["product_code"] == "L" and e["payment_status"] == "paid"
    assert e["amount_paid"] == 1.70 * 4800


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"): fn(); print("PASS", name)
