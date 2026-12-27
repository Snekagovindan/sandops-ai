"""Analyse extracted handwritten sand sales reports."""
import pandas as pd
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PRICES={"P":5900,"M":5300,"L":4800}
NAMES={"P":"P-Sand","M":"M-Sand","L":"Local M-Sand"}
def load():
    df=pd.read_csv(ROOT/"data"/"sample_reports_extracted.csv",parse_dates=["date"])
    df["product"]=df.product_code.map(NAMES).fillna(df.product_code)
    df["expected_amount"]=df.apply(lambda r: round(r.quantity_units*PRICES[r.product_code],2) if r.product_code in PRICES else None,axis=1)
    df["payment_status"]=df.amount_paid.notna().map({True:"Paid",False:"Pending"})
    df["pending_amount"]=df.apply(lambda r: r.expected_amount if pd.isna(r.amount_paid) else 0,axis=1)
    return df
def summary(df):
    return df.groupby(["date","product"]).agg(vehicles=("vehicle_number","count"),
        quantity_units=("quantity_units","sum"),amount_paid=("amount_paid","sum"),
        pending_amount=("pending_amount","sum")).reset_index()
if __name__=="__main__":
    df=load(); s=summary(df); print(s.to_string(index=False))
    print("\nTotal vehicles:",len(df),"| Unique vehicles:",df.vehicle_number.nunique())
    print("Total quantity:",round(df.quantity_units.sum(),2),"units")
    print("Amount paid: Rs",int(df.amount_paid.sum()),"| Pending (expected): Rs",int(df.pending_amount.sum()))
    s.to_csv(ROOT/"reports"/"daily_summary.csv",index=False)
