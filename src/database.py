"""SandOps core: database + inventory logic (no Streamlit needed here)."""
import hashlib, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "sandops.db"
SCHEMA = ROOT / "sql" / "schema.sql"

def connect(db_path=DB_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path); conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON"); return conn

def init_db(db_path=DB_PATH):
    conn = connect(db_path)
    conn.executescript(SCHEMA.read_text())
    conn.executemany("INSERT OR IGNORE INTO branches(name,location) VALUES(?,?)",
        [(f"Branch {i}", "Salem, Tamil Nadu") for i in range(1,5)])
    conn.executemany("INSERT OR IGNORE INTO products(name) VALUES(?)", [("M-Sand",),("P-Sand",)])
    conn.commit(); return conn

def _id(conn, table, name):
    return conn.execute(f"SELECT id FROM {table} WHERE name=?", (name,)).fetchone()[0]

def add_transaction(conn, date, branch, product, tx_type, quantity, price=None,
                    vehicle_number=None, vehicle_type=None, customer=None, supplier=None,
                    entry_time=None, exit_time=None, payment_status="not_applicable",
                    source="manual", notes=None):
    """Add one stock movement. Returns id, or None if exact duplicate (OCR re-upload)."""
    if quantity <= 0: raise ValueError("Quantity must be greater than 0")
    vehicle_id = customer_id = supplier_id = None
    if vehicle_number:
        conn.execute("INSERT OR IGNORE INTO vehicles(registration_number,vehicle_type) VALUES(?,?)",
                     (vehicle_number.upper().replace(" ",""), vehicle_type))
        vehicle_id = conn.execute("SELECT id FROM vehicles WHERE registration_number=?",
                                  (vehicle_number.upper().replace(" ",""),)).fetchone()[0]
    if customer:
        conn.execute("INSERT OR IGNORE INTO customers(name) VALUES(?)", (customer,))
        customer_id = conn.execute("SELECT id FROM customers WHERE name=?", (customer,)).fetchone()[0]
    if supplier:
        conn.execute("INSERT OR IGNORE INTO suppliers(name) VALUES(?)", (supplier,))
        supplier_id = conn.execute("SELECT id FROM suppliers WHERE name=?", (supplier,)).fetchone()[0]
    total = round(quantity*price,2) if price is not None else None
    key = hashlib.sha256(f"{date}|{branch}|{product}|{tx_type}|{quantity}|{vehicle_number}|{entry_time}".encode()).hexdigest()
    try:
        cur = conn.execute("""INSERT INTO stock_transactions
          (transaction_date,branch_id,product_id,transaction_type,quantity_units,price_per_unit,
           total_amount,vehicle_id,customer_id,supplier_id,entry_time,exit_time,payment_status,source,notes,dedupe_key)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
          (date,_id(conn,"branches",branch),_id(conn,"products",product),tx_type,quantity,price,total,
           vehicle_id,customer_id,supplier_id,entry_time,exit_time,payment_status,source,notes,key))
        conn.commit(); return cur.lastrowid
    except sqlite3.IntegrityError:
        conn.rollback(); return None  # duplicate: same report uploaded twice

def closing_stock(conn, branch, product, upto_date=None):
    """Closing = opening + incoming + transfer_in - outgoing - transfer_out (+/- adjustment)."""
    q = """SELECT COALESCE(SUM(CASE transaction_type
             WHEN 'outgoing' THEN -quantity_units WHEN 'transfer_out' THEN -quantity_units
             ELSE quantity_units END),0) FROM stock_transactions t
           JOIN branches b ON b.id=t.branch_id JOIN products p ON p.id=t.product_id
           WHERE b.name=? AND p.name=?"""
    args=[branch,product]
    if upto_date: q+=" AND t.transaction_date<=?"; args.append(upto_date)
    return round(conn.execute(q,args).fetchone()[0],3)

def daily_summary(conn, date):
    rows = conn.execute("""SELECT b.name branch,p.name product,
      SUM(CASE WHEN t.transaction_type='incoming' THEN t.quantity_units ELSE 0 END) incoming,
      SUM(CASE WHEN t.transaction_type='outgoing' THEN t.quantity_units ELSE 0 END) outgoing,
      SUM(CASE WHEN t.transaction_type='outgoing' THEN COALESCE(t.total_amount,0) ELSE 0 END) sales,
      COUNT(DISTINCT t.vehicle_id) vehicles
      FROM stock_transactions t JOIN branches b ON b.id=t.branch_id JOIN products p ON p.id=t.product_id
      WHERE t.transaction_date=? GROUP BY b.name,p.name ORDER BY b.name,p.name""",(date,)).fetchall()
    return [dict(r) for r in rows]

def low_stock_alerts(conn, threshold=20):
    alerts=[]
    for b in [r[0] for r in conn.execute("SELECT name FROM branches")]:
        for p in ("M-Sand","P-Sand"):
            s=closing_stock(conn,b,p)
            if s<threshold: alerts.append({"branch":b,"product":p,"stock":s})
    return alerts
