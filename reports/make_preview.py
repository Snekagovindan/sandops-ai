"""Generate standalone preview (HTML + PNG) of the 2026-11-13 digital report."""
import sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import webapp

con = webapp.db()
rows = webapp.search(con, {"date": "2026-11-13"})
t = webapp.totals(rows)
body = webapp.search_bar({"date": "2026-11-13"}) + \
    webapp.totals_cards(t, "Digital Report - 2026-11-13") + \
    f"<div class='card'><h2>Vehicle Entries ({len(rows)})</h2>{webapp.report_table(rows, show_date=False)}</div>"
(ROOT / "reports" / "digital_report_preview.html").write_text(webapp.page("Digital Report 2026-11-13", body))

# PNG rendering of the same table with PIL
from PIL import Image, ImageDraw, ImageFont
def font(size, bold=False):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()
W, rh = 1240, 34
H = 300 + rh * (len(rows) + 1) + 70
img = Image.new("RGB", (W, H), "#eef1f5"); d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 86], fill="#16324f")
d.text((28, 18), "SandOps - Digital Daily Reports", font=font(26, True), fill="white")
d.text((28, 52), "M-Sand & P-Sand Distribution | Salem - Branch 1", font=font(15), fill="#b9cbdd")
d.rounded_rectangle([28, 104, W-28, 162], 8, fill="white", outline="#d8dee6")
d.text((48, 116), "Search:   Date  2026-11-13      Vehicle Number ____________      Product: All      Payment: Paid + Pending",
       font=font(16), fill="#1c2733")
units = "   |   ".join(f"{webapp.PRODUCTS.get(c,c)}: {u:.2f} units" for c, u in sorted(t["units"].items()))
d.rounded_rectangle([28, 176, W-28, 272], 8, fill="white", outline="#d8dee6")
d.text((48, 188), "Digital Report - 2026-11-13", font=font(19, True), fill="#16324f")
stats = [("VEHICLES", str(t["vehicles"])), ("AMOUNT PAID", webapp.money(t["paid"])),
         ("AMOUNT PENDING", webapp.money(t["pending"])), ("PENDING ENTRIES", str(t["pending_rows"]))]
for i, (label, val) in enumerate(stats):
    x = 48 + i * 290
    d.text((x, 222), label, font=font(12, True), fill="#5b6b7a")
    d.text((x, 240), val, font=font(22, True), fill="#16324f")
d.text((48, 278 - 24), "", font=font(14), fill="#1c2733")
cols = [("S.No", 48), ("Time", 110), ("Vehicle Number", 220), ("Product", 430),
        ("Quantity (units)", 610), ("Amount", 790), ("Payment", 950)]
y = 292
d.rectangle([28, y, W-28, y+rh], fill="#16324f")
for name, x in cols: d.text((x, y+8), name, font=font(15, True), fill="white")
y += rh
for i, r in enumerate(rows):
    if i % 2 == 0: d.rectangle([28, y, W-28, y+rh], fill="white")
    paid = r["amount_paid"] is not None
    amt = r["amount_paid"] if paid else webapp.expected(r["product_code"], r["quantity_units"])
    vals = [str(r["serial_no"]), r["entry_time"], r["vehicle_number"],
            webapp.PRODUCTS.get(r["product_code"], r["product_code"]),
            f"{r['quantity_units']:.2f}", webapp.money(amt), "Paid" if paid else "Pending"]
    for (name, x), val in zip(cols, vals):
        color = "#1d7a3a" if val == "Paid" else "#c2410c" if val == "Pending" else "#1c2733"
        d.text((x, y+8), val, font=font(15, name in ("Vehicle Number", "Payment")), fill=color)
    y += rh
d.text((48, y+16), f"Quantity sold: {units}", font=font(16, True), fill="#16324f")
img.save(ROOT / "reports" / "digital_report_preview.png")
print("rows", len(rows), "totals", t)
