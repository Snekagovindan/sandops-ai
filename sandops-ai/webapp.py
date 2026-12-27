"""
SandOps - Digital Daily Report System
======================================
My family's M-Sand / P-Sand business in Salem kept daily sales in a
handwritten notebook: vehicle number, time, quantity, product, amount.
Staff photograph the page and send it. This system turns that photo into a
permanent digital report that can be searched any time - by date, time or
vehicle number - even years later.

Run (no installation needed, Python standard library only):
    python webapp.py
Then open http://127.0.0.1:8000 in the browser.
"""
import csv, html, io, json, os, re, sqlite3, sys, urllib.parse
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "digital_reports.db"
UPLOADS = ROOT / "data" / "uploads"
SEED_CSV = ROOT / "data" / "sample_reports_extracted.csv"
PRICES = {"P": 5900, "M": 5300, "L": 4800}          # rupees per unit
PRODUCTS = {"P": "P-Sand", "M": "M-Sand", "L": "Local M-Sand"}
BRANCH = "Salem - Branch 1"

# ---------------------------------------------------------------- database
def db():
    DB.parent.mkdir(parents=True, exist_ok=True); UPLOADS.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    con.executescript("""
    CREATE TABLE IF NOT EXISTS entries(
      id INTEGER PRIMARY KEY, report_date TEXT, serial_no INTEGER, entry_time TEXT,
      vehicle_number TEXT, quantity_units REAL, product_code TEXT,
      amount_paid REAL, branch TEXT DEFAULT 'Salem - Branch 1',
      source TEXT DEFAULT 'manual', upload_id INTEGER);
    CREATE TABLE IF NOT EXISTS uploads(
      id INTEGER PRIMARY KEY, filename TEXT, report_date TEXT,
      uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP, ocr_status TEXT);
    CREATE INDEX IF NOT EXISTS idx_entries_date ON entries(report_date);
    CREATE INDEX IF NOT EXISTS idx_entries_vehicle ON entries(vehicle_number);
    """)
    if con.execute("SELECT COUNT(*) FROM entries").fetchone()[0] == 0 and SEED_CSV.exists():
        with open(SEED_CSV, newline="") as f:
            for r in csv.DictReader(f):
                con.execute("INSERT INTO entries(report_date,serial_no,entry_time,vehicle_number,"
                            "quantity_units,product_code,amount_paid,branch,source) VALUES(?,?,?,?,?,?,?,?,?)",
                    (r["date"], r["serial_no"] or None, r["time"], r["vehicle_number"],
                     float(r["quantity_units"]), r["product_code"],
                     float(r["amount_paid"]) if r["amount_paid"] else None, BRANCH, "sample report"))
        con.commit()
    return con

def expected(code, qty): return round(PRICES[code] * qty, 2) if code in PRICES else None
def money(v): return "-" if v is None else f"Rs {v:,.0f}"
def esc(v): return html.escape("" if v is None else str(v))

def search(con, q):
    sql, args = "SELECT * FROM entries WHERE 1=1", []
    if q.get("date"):    sql += " AND report_date=?"; args.append(q["date"])
    if q.get("vehicle"): sql += " AND vehicle_number LIKE ?"; args.append("%" + q["vehicle"].upper().replace(" ", "") + "%")
    if q.get("product"): sql += " AND product_code=?"; args.append(q["product"])
    if q.get("status") == "paid":    sql += " AND amount_paid IS NOT NULL"
    if q.get("status") == "pending": sql += " AND amount_paid IS NULL"
    if q.get("time"):    sql += " AND entry_time LIKE ?"; args.append("%" + q["time"] + "%")
    return con.execute(sql + " ORDER BY report_date DESC, serial_no", args).fetchall()

def totals(rows):
    t = {"vehicles": len(rows), "units": {}, "paid": 0.0, "pending": 0.0, "pending_rows": 0}
    for r in rows:
        t["units"][r["product_code"]] = round(t["units"].get(r["product_code"], 0) + r["quantity_units"], 2)
        if r["amount_paid"] is not None: t["paid"] += r["amount_paid"]
        else:
            t["pending_rows"] += 1
            t["pending"] += expected(r["product_code"], r["quantity_units"]) or 0
    return t

# ------------------------------------------------------------------- pages
CSS = """*{box-sizing:border-box}body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#eef1f5;color:#1c2733}
header{background:#16324f;color:#fff;padding:18px 28px;display:flex;justify-content:space-between;align-items:center}
header h1{margin:0;font-size:22px;letter-spacing:.3px}header p{margin:3px 0 0;color:#b9cbdd;font-size:13px}
nav a{color:#fff;text-decoration:none;margin-left:18px;font-size:14px;font-weight:600}
main{max-width:1180px;margin:24px auto;padding:0 18px 40px}.card{background:#fff;border:1px solid #d8dee6;border-radius:8px;padding:20px;margin-bottom:18px}
h2{margin:0 0 14px;font-size:17px;color:#16324f}.grid{display:flex;gap:14px;flex-wrap:wrap}
.stat{flex:1;min-width:160px;background:#f6f8fa;border:1px solid #d8dee6;border-top:4px solid #16324f;border-radius:6px;padding:14px}
.stat b{display:block;font-size:22px;color:#16324f}.stat span{font-size:12px;color:#5b6b7a;text-transform:uppercase;letter-spacing:.5px}
label{font-size:12px;font-weight:600;color:#5b6b7a;display:block;margin-bottom:4px}
input,select{padding:9px 10px;border:1px solid #b9c4d0;border-radius:5px;font-size:14px;background:#fff}
button,.btn{background:#16324f;color:#fff;border:0;padding:10px 18px;border-radius:5px;font-size:14px;font-weight:600;cursor:pointer;text-decoration:none;display:inline-block}
.btn.light{background:#fff;color:#16324f;border:1px solid #16324f}
table{width:100%;border-collapse:collapse;font-size:14px}th{background:#16324f;color:#fff;text-align:left;padding:10px}
td{padding:9px 10px;border-bottom:1px solid #e3e8ee}tr:nth-child(even) td{background:#f8fafc}
.paid{color:#1d7a3a;font-weight:700}.pending{color:#c2410c;font-weight:700}.muted{color:#5b6b7a;font-size:13px}
.payfilter{display:flex;gap:0;border:2px solid #16324f;border-radius:6px;overflow:hidden}
.payfilter a{padding:10px 20px;text-decoration:none;font-weight:700;font-size:15px;color:#16324f;background:#fff}
.payfilter a.on{background:#16324f;color:#fff}.payfilter a.on-paid{background:#1d7a3a;color:#fff}.payfilter a.on-pending{background:#c2410c;color:#fff}
.flex{display:flex;gap:14px;flex-wrap:wrap;align-items:end}.grow{flex:1}.side{display:flex;gap:18px;flex-wrap:wrap}.side>div{flex:1;min-width:320px}
img.report{width:100%;border:1px solid #d8dee6;border-radius:6px}
@media print{header,nav,.noprint{display:none}body{background:#fff}main{margin:0}.card{border:0}}"""

def page(title, body):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} - SandOps</title>
<style>{CSS}</style></head><body>
<header><div><h1>SandOps - Digital Daily Reports</h1>
<p>M-Sand &amp; P-Sand Distribution | {BRANCH}</p></div>
<nav><a href="/">Reports</a><a href="/upload">Upload Report Photo</a><a href="/entry">Add Entry</a></nav></header>
<main>{body}</main></body></html>"""

def search_bar(q):
    opts = "".join(f'<option value="{c}" {"selected" if q.get("product")==c else ""}>{n}</option>' for c, n in PRODUCTS.items())
    st = q.get("status", "")
    base = {k: v for k, v in q.items() if v and k != "status"}
    def paylink(label, val, cls):
        qq = dict(base); 
        if val: qq["status"] = val
        href = "/?" + urllib.parse.urlencode(qq) if qq else "/"
        return f'<a class="{cls if st==val else ""}" href="{href}">{label}</a>'
    return f"""<div class="card noprint"><h2>Search Digital Reports</h2>
<div class="flex" style="margin-bottom:16px"><div><label>Payment Status - tap to filter</label>
<div class="payfilter">{paylink("All Entries","","on")}{paylink("&#10003; Paid Only","paid","on-paid")}{paylink("&#9203; Pending Only","pending","on-pending")}</div></div>
<p class="muted" style="margin:0">Select <b>Paid</b> to see only paid entries, <b>Pending</b> to see only pending entries.</p></div>
<form method="get" action="/"><div class="flex">
<div><label>Date</label><input type="date" name="date" value="{esc(q.get('date',''))}"></div>
<div class="grow"><label>Vehicle Number</label><input style="width:100%" name="vehicle" placeholder="e.g. TN54AB" value="{esc(q.get('vehicle',''))}"></div>
<div><label>Time</label><input name="time" placeholder="e.g. 10:25" value="{esc(q.get('time',''))}"></div>
<div><label>Product</label><select name="product"><option value="">All products</option>{opts}</select></div>
<div><label>Payment</label><select name="status"><option value="">Paid + Pending</option>
<option value="paid" {"selected" if st=="paid" else ""}>Paid only</option>
<option value="pending" {"selected" if st=="pending" else ""}>Pending only</option></select></div>
<button type="submit">Search</button><a class="btn light" href="/">Clear</a></div></form></div>"""

def report_table(rows, show_date=True):
    out = ["<table><tr>" + ("<th>Date</th>" if show_date else "") +
           "<th>S.No</th><th>Time</th><th>Vehicle Number</th><th>Product</th><th>Quantity (units)</th>"
           "<th>Amount</th><th>Payment</th><th class='noprint'></th></tr>"]
    for r in rows:
        paid = r["amount_paid"] is not None
        amt = r["amount_paid"] if paid else expected(r["product_code"], r["quantity_units"])
        out.append("<tr>" + (f"<td>{esc(r['report_date'])}</td>" if show_date else "") +
            f"<td>{esc(r['serial_no'])}</td><td>{esc(r['entry_time'])}</td><td><b>{esc(r['vehicle_number'])}</b></td>"
            f"<td>{esc(PRODUCTS.get(r['product_code'], r['product_code']))}</td><td>{r['quantity_units']:.2f}</td>"
            f"<td>{money(amt)}</td><td class='{'paid' if paid else 'pending'}'>{'Paid' if paid else 'Pending'}</td>"
            f"<td class='noprint'><a href='/entry?id={r['id']}'>Edit</a></td></tr>")
    return "".join(out) + "</table>" if rows else "<p class='muted'>No entries found.</p>"

def totals_cards(t, heading):
    units = " &nbsp;|&nbsp; ".join(f"{PRODUCTS.get(c,c)}: <b>{u:.2f} units</b>" for c, u in sorted(t["units"].items())) or "-"
    return f"""<div class="card"><h2>{esc(heading)}</h2><div class="grid">
<div class="stat"><span>Vehicles</span><b>{t['vehicles']}</b></div>
<div class="stat"><span>Amount Paid</span><b>{money(t['paid'])}</b></div>
<div class="stat"><span>Amount Pending</span><b>{money(t['pending'])}</b></div>
<div class="stat"><span>Pending Entries</span><b>{t['pending_rows']}</b></div></div>
<p style="margin:14px 0 0">Quantity sold: {units}</p></div>"""

def home(con, q):
    rows = search(con, q)
    dates = [r[0] for r in con.execute("SELECT DISTINCT report_date FROM entries ORDER BY report_date DESC")]
    links = " &nbsp; ".join(f"<a href='/?date={d}'>{d}</a>" for d in dates)
    qs = urllib.parse.urlencode({k: v for k, v in q.items() if v})
    title = f"Digital Report - {q['date']}" if q.get("date") else "Digital Reports - All Dates"
    return page("Reports", search_bar(q) + totals_cards(totals(rows), title) + f"""
<div class="card"><div class="flex" style="justify-content:space-between"><h2 style="margin:0">Vehicle Entries ({len(rows)})</h2>
<span class="noprint"><a class="btn light" href="/export.csv?{qs}">Download CSV</a>
<a class="btn light" href="/print?{qs}">Print Report</a></span></div>
<p class="muted noprint">Report dates: {links}</p>{report_table(rows, show_date=not q.get("date"))}</div>""")

def entry_form(con, q, msg=""):
    r = con.execute("SELECT * FROM entries WHERE id=?", (q.get("id"),)).fetchone() if q.get("id") else None
    v = lambda k, d="": esc(r[k]) if r and r[k] is not None else d
    opts = "".join(f'<option value="{c}" {"selected" if r and r["product_code"]==c else ""}>{n} (Rs {PRICES.get(c,"-")}/unit)</option>' for c, n in PRODUCTS.items())
    return page("Entry", f"""<div class="card"><h2>{'Edit' if r else 'Add'} Vehicle Entry</h2>
<p class="muted">{esc(msg)}</p><form method="post" action="/entry">
<input type="hidden" name="id" value="{v('id')}"><div class="flex">
<div><label>Date</label><input type="date" name="report_date" required value="{v('report_date', date.today().isoformat())}"></div>
<div><label>S.No</label><input type="number" name="serial_no" value="{v('serial_no')}"></div>
<div><label>Time</label><input name="entry_time" placeholder="10:25 AM" required value="{v('entry_time')}"></div>
<div><label>Vehicle Number</label><input name="vehicle_number" required value="{v('vehicle_number')}"></div>
<div><label>Product</label><select name="product_code">{opts}</select></div>
<div><label>Quantity (units)</label><input type="number" step="0.01" min="0" name="quantity_units" required value="{v('quantity_units')}"></div>
<div><label>Amount Paid (blank = pending)</label><input type="number" step="1" name="amount_paid" value="{v('amount_paid')}"></div>
<button type="submit">Save Entry</button></div></form></div>""")

def upload_page(msg=""):
    return page("Upload", f"""<div class="card"><h2>Upload Handwritten Report Photo</h2>
<p class="muted">Staff send the daily notebook page photo. Upload it here - the photo is stored
permanently and the entries are saved as a digital report after review.</p><p>{esc(msg)}</p>
<form method="post" action="/upload" enctype="multipart/form-data"><div class="flex">
<div><label>Report Date</label><input type="date" name="report_date" required value="{date.today().isoformat()}"></div>
<div class="grow"><label>Report Photo (JPG/PNG)</label><input type="file" name="photo" accept="image/*" required></div>
<button type="submit">Upload &amp; Review</button></div></form></div>""")

def try_ocr(path):
    """Experimental OCR help: try PaddleOCR/EasyOCR if installed, else manual entry."""
    sys.path.insert(0, str(ROOT / "src"))
    try:
        from ocr.extract_report import ocr_lines, parse_line
        return [parse_line(l) for l in ocr_lines(path)], "Experimental OCR filled some fields - please check every row before saving."
    except Exception as e:
        return [], "Enter the rows from the photo in the review table. OCR help is experimental and is not installed here."

def review_page(con, upload_id):
    u = con.execute("SELECT * FROM uploads WHERE id=?", (upload_id,)).fetchone()
    if not u: return page("Review", "<div class='card'>Upload not found.</div>")
    ocr_rows, note = try_ocr(UPLOADS / u["filename"]) if u["ocr_status"] == "pending" else ([], u["ocr_status"])
    rows_html = ""
    prefill = ocr_rows or [{}] * 10
    for i, o in enumerate(prefill, 1):
        nums = o.get("numbers_found") or []
        rows_html += f"""<tr><td><input name="serial_no" size="3" value="{i}"></td>
<td><input name="entry_time" size="9" placeholder="10:25 AM"></td>
<td><input name="vehicle_number" size="14" value="{esc(o.get('vehicle_number') or '')}"></td>
<td><select name="product_code">{''.join(f'<option value="{c}" {"selected" if o.get("product_code")==c else ""}>{n}</option>' for c,n in PRODUCTS.items())}</select></td>
<td><input name="quantity_units" size="6" type="number" step="0.01" value="{esc(nums[0] if nums else '')}"></td>
<td><input name="amount_paid" size="9" type="number" placeholder="blank=pending"></td></tr>"""
    return page("Review", f"""<div class="side"><div class="card"><h2>Report Photo - {esc(u['report_date'])}</h2>
<img class="report" src="/uploads/{esc(u['filename'])}"></div>
<div class="card"><h2>Review Entries Before Saving</h2><p class="muted">{esc(note)}</p>
<form method="post" action="/save_rows"><input type="hidden" name="upload_id" value="{u['id']}">
<input type="hidden" name="report_date" value="{esc(u['report_date'])}">
<table><tr><th>S.No</th><th>Time</th><th>Vehicle</th><th>Product</th><th>Qty</th><th>Amount Paid</th></tr>{rows_html}</table>
<p><button type="submit">Save Digital Report</button></p></form></div></div>""")

# ------------------------------------------------------------------ server
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_body(self, body, ctype="text/html; charset=utf-8", code=200, extra=None):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(data)
    def redirect(self, to):
        self.send_response(303); self.send_header("Location", to); self.end_headers()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); con = db()
        if u.path == "/": self.send_body(home(con, q))
        elif u.path == "/entry": self.send_body(entry_form(con, q))
        elif u.path == "/upload": self.send_body(upload_page())
        elif u.path == "/review": self.send_body(review_page(con, q.get("id")))
        elif u.path == "/print":
            rows = search(con, q)
            self.send_body(page("Print", totals_cards(totals(rows), "Daily Digital Report - " + (q.get("date") or "All Dates")) +
                f"<div class='card'>{report_table(rows)}</div><script>window.print()</script>"))
        elif u.path == "/export.csv":
            rows = search(con, q); buf = io.StringIO(); w = csv.writer(buf)
            w.writerow(["date","serial_no","time","vehicle_number","product","quantity_units","amount","payment_status","branch"])
            for r in rows:
                paid = r["amount_paid"] is not None
                w.writerow([r["report_date"],r["serial_no"],r["entry_time"],r["vehicle_number"],
                    PRODUCTS.get(r["product_code"],r["product_code"]),r["quantity_units"],
                    r["amount_paid"] if paid else expected(r["product_code"],r["quantity_units"]),
                    "Paid" if paid else "Pending",r["branch"]])
            self.send_body(buf.getvalue(), "text/csv", extra={"Content-Disposition":"attachment; filename=digital_report.csv"})
        elif u.path == "/api/search":
            rows = [dict(r) for r in search(con, q)]
            self.send_body(json.dumps({"count":len(rows),"totals":totals(search(con,q)),"entries":rows}), "application/json")
        elif u.path.startswith("/uploads/"):
            f = UPLOADS / Path(u.path).name
            if f.exists(): self.send_body(f.read_bytes(), "image/jpeg" if f.suffix.lower() in (".jpg",".jpeg") else "image/png")
            else: self.send_body("Not found", code=404)
        else: self.send_body("Not found", code=404)
        con.close()

    def do_POST(self):
        u = urllib.parse.urlparse(self.path); con = db()
        length = int(self.headers.get("Content-Length", 0)); raw = self.rfile.read(length)
        if u.path == "/upload":
            fields, photo = parse_multipart(raw, self.headers.get("Content-Type",""))
            if not photo: self.send_body(upload_page("Please choose a photo.")); return
            name = re.sub(r"[^A-Za-z0-9._-]", "_", photo[0]) or "report.jpg"
            name = f"{fields.get('report_date','report')}_{name}"
            (UPLOADS / name).write_bytes(photo[1])
            cur = con.execute("INSERT INTO uploads(filename,report_date,ocr_status) VALUES(?,?,?)",
                              (name, fields.get("report_date"), "pending")); con.commit()
            self.redirect(f"/review?id={cur.lastrowid}")
        elif u.path in ("/entry", "/save_rows"):
            form = urllib.parse.parse_qs(raw.decode())
            g = lambda k: form.get(k, [""])[0].strip()
            if u.path == "/entry":
                vals = (g("report_date"), g("serial_no") or None, g("entry_time"),
                        g("vehicle_number").upper().replace(" ",""), float(g("quantity_units") or 0),
                        g("product_code"), float(g("amount_paid")) if g("amount_paid") else None)
                if g("id"):
                    con.execute("UPDATE entries SET report_date=?,serial_no=?,entry_time=?,vehicle_number=?,"
                                "quantity_units=?,product_code=?,amount_paid=? WHERE id=?", vals + (g("id"),))
                else:
                    con.execute("INSERT INTO entries(report_date,serial_no,entry_time,vehicle_number,quantity_units,"
                                "product_code,amount_paid,branch) VALUES(?,?,?,?,?,?,?,?)", vals + (BRANCH,))
                con.commit(); self.redirect("/?date=" + g("report_date"))
            else:
                n = len(form.get("vehicle_number", [])); saved = 0
                for i in range(n):
                    veh = form["vehicle_number"][i].strip()
                    if not veh: continue
                    amt = form["amount_paid"][i].strip()
                    con.execute("INSERT INTO entries(report_date,serial_no,entry_time,vehicle_number,quantity_units,"
                        "product_code,amount_paid,branch,source,upload_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (g("report_date"), form["serial_no"][i] or None, form["entry_time"][i],
                         veh.upper().replace(" ",""), float(form["quantity_units"][i] or 0),
                         form["product_code"][i], float(amt) if amt else None, BRANCH, "uploaded photo", g("upload_id")))
                    saved += 1
                con.execute("UPDATE uploads SET ocr_status=? WHERE id=?", (f"saved {saved} entries", g("upload_id")))
                con.commit(); self.redirect("/?date=" + g("report_date"))
        else: self.send_body("Not found", code=404)
        con.close()

def parse_multipart(raw, ctype):
    """Minimal multipart/form-data parser (standard library only)."""
    m = re.search(r"boundary=([^;]+)", ctype)
    if not m: return {}, None
    boundary = b"--" + m.group(1).strip().strip('"').encode()
    fields, photo = {}, None
    for part in raw.split(boundary):
        if b"\r\n\r\n" not in part: continue
        head, body = part.split(b"\r\n\r\n", 1); body = body.rstrip(b"\r\n")
        name = re.search(rb'name="([^"]+)"', head); fname = re.search(rb'filename="([^"]*)"', head)
        if not name: continue
        if fname and fname.group(1): photo = (fname.group(1).decode(), body)
        else: fields[name.group(1).decode()] = body.decode(errors="ignore")
    return fields, photo

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000")); db().close()
    print(f"SandOps Digital Reports running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
