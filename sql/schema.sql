-- SandOps schema (SQLite for MVP; same design moves to PostgreSQL later)
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS branches(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, location TEXT, is_active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','branch_staff','viewer')), branch_id INTEGER REFERENCES branches(id));
CREATE TABLE IF NOT EXISTS products(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE CHECK(name IN ('M-Sand','P-Sand')), unit TEXT NOT NULL DEFAULT 'unit');
CREATE TABLE IF NOT EXISTS vehicles(
 id INTEGER PRIMARY KEY, registration_number TEXT NOT NULL UNIQUE, vehicle_type TEXT, capacity_units REAL CHECK(capacity_units>0));
CREATE TABLE IF NOT EXISTS customers(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT, customer_type TEXT);
CREATE TABLE IF NOT EXISTS suppliers(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT);
-- One row = one stock movement. This single table prevents double counting:
-- sale/purchase/transfer/adjustment are types, inventory is derived, never stored twice.
CREATE TABLE IF NOT EXISTS stock_transactions(
 id INTEGER PRIMARY KEY,
 transaction_date TEXT NOT NULL, branch_id INTEGER NOT NULL REFERENCES branches(id),
 product_id INTEGER NOT NULL REFERENCES products(id),
 transaction_type TEXT NOT NULL CHECK(transaction_type IN ('opening','incoming','outgoing','transfer_in','transfer_out','adjustment')),
 quantity_units REAL NOT NULL CHECK(quantity_units>0),
 price_per_unit REAL CHECK(price_per_unit>=0), total_amount REAL,
 vehicle_id INTEGER REFERENCES vehicles(id), customer_id INTEGER REFERENCES customers(id),
 supplier_id INTEGER REFERENCES suppliers(id), entry_time TEXT, exit_time TEXT,
 payment_status TEXT CHECK(payment_status IN ('paid','pending','partial','not_applicable')),
 source TEXT NOT NULL DEFAULT 'manual' CHECK(source IN ('manual','ocr','cctv','import')),
 source_report_id INTEGER, notes TEXT, created_by TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 -- duplicate guard for OCR re-uploads
 dedupe_key TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS branch_transfers(
 id INTEGER PRIMARY KEY, transfer_date TEXT NOT NULL,
 from_branch_id INTEGER NOT NULL REFERENCES branches(id), to_branch_id INTEGER NOT NULL REFERENCES branches(id),
 product_id INTEGER NOT NULL REFERENCES products(id), quantity_units REAL NOT NULL CHECK(quantity_units>0),
 vehicle_id INTEGER REFERENCES vehicles(id), notes TEXT,
 CHECK(from_branch_id<>to_branch_id));
CREATE TABLE IF NOT EXISTS uploaded_reports(
 id INTEGER PRIMARY KEY, file_name TEXT NOT NULL, file_hash TEXT NOT NULL UNIQUE,
 branch_id INTEGER REFERENCES branches(id), report_date TEXT, uploaded_by TEXT,
 status TEXT DEFAULT 'pending_review', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ocr_extractions(
 id INTEGER PRIMARY KEY, report_id INTEGER NOT NULL REFERENCES uploaded_reports(id),
 raw_text TEXT, extracted_json TEXT, confidence REAL, reviewed_by TEXT, reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS audit_logs(
 id INTEGER PRIMARY KEY, user_name TEXT, action TEXT NOT NULL, table_name TEXT,
 record_id INTEGER, old_value TEXT, new_value TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_tx_date_branch ON stock_transactions(transaction_date,branch_id,product_id);
CREATE INDEX IF NOT EXISTS idx_tx_vehicle ON stock_transactions(vehicle_id);
