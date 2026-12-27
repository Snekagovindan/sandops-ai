"""Create realistic SYNTHETIC sample data. Never put real business data on GitHub."""
import random, sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from database import init_db, add_transaction, DB_PATH

def main():
    if DB_PATH.exists(): DB_PATH.unlink()
    conn = init_db(); random.seed(42)
    today = date.today()
    for b in range(1,5):
        for p in ("M-Sand","P-Sand"):
            add_transaction(conn, str(today-timedelta(days=30)), f"Branch {b}", p, "opening",
                            random.choice([80,100,120]), notes="Sample opening stock")
    for d in range(30):
        day = str(today-timedelta(days=29-d))
        for b in range(1,5):
            for _ in range(random.randint(2,5)):
                product = random.choice(["M-Sand","P-Sand"])
                if random.random()<0.35:
                    add_transaction(conn,day,f"Branch {b}",product,"incoming",random.choice([3,4.5,6]),
                        price=random.choice([3800,4000]),vehicle_number=f"TN30AB{random.randint(1000,9999)}",
                        vehicle_type="12-wheel",supplier="Sample Supplier",entry_time="09:30")
                else:
                    qty=random.choice([1,1.5,2,2.5,3])
                    add_transaction(conn,day,f"Branch {b}",product,"outgoing",qty,
                        price=random.choice([5200,5500,5800]),vehicle_number=f"TN30CD{random.randint(1000,9999)}",
                        vehicle_type="Tipper",customer="Sample Customer",entry_time="11:00",
                        payment_status=random.choice(["paid","pending"]))
    print("Sample database created:", DB_PATH)
if __name__=="__main__": main()
