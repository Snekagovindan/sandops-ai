import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]/"src"))
from database import init_db, add_transaction, closing_stock

def test_closing_stock_example(tmp_path):
    conn=init_db(tmp_path/"t.db")
    add_transaction(conn,"2026-12-26","Branch 1","M-Sand","opening",100)
    add_transaction(conn,"2026-12-26","Branch 1","M-Sand","incoming",6,vehicle_number="TN30AB12**")
    add_transaction(conn,"2026-12-26","Branch 1","M-Sand","outgoing",2.5,price=5500)
    assert closing_stock(conn,"Branch 1","M-Sand")==103.5

def test_duplicate_blocked(tmp_path):
    conn=init_db(tmp_path/"t.db")
    a=add_transaction(conn,"2026-12-26","Branch 1","P-Sand","outgoing",1.5,vehicle_number="TN30CD11**",entry_time="10:00")
    b=add_transaction(conn,"2026-12-26","Branch 1","P-Sand","outgoing",1.5,vehicle_number="TN30CD11**",entry_time="10:00")
    assert a is not None and b is None
