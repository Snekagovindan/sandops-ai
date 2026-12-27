# SandOps — Digital Daily Reports for Our Sand Business

My family runs an M-Sand and P-Sand business in Salem. At the branch,
the daily sales are written by hand in a notebook: time, vehicle number,
quantity, product and amount. Staff take a photo and send it.

The problem is simple. A notebook page is hard to search. If I want to
check one vehicle on one old date, I must search page by page.

So I made this small web app. The report photo is uploaded, the rows are
entered in a review table, and they are saved in a database. After that,
I can search by date, time or vehicle number any time, even after years.

## What it does

- Upload the daily report photo. The photo is saved with the report.
- Enter the rows manually in the review table, beside the photo.
- OCR help is experimental. If PaddleOCR or EasyOCR is installed, it can
  try to fill some fields, but I still check every row myself. The sample
  rows in this repo were entered and checked manually, not read by OCR.
- Search by date, time, vehicle number and product.
- Paid button shows only paid entries. Pending button shows only
  pending entries.
- Daily report shows vehicles, units by product, paid amount and
  pending amount. I can print it or download it as CSV.
- A small rule-based parser can also read staff text messages like
  "TN54AB29** 0.8 L 3840 paid" and make one entry from it. This is
  simple keyword and pattern matching, not a trained model.

Product codes in our notebook: P = P-Sand (Rs 5,900 per unit),
M = M-Sand (Rs 5,300 per unit), L = Local M-Sand (Rs 4,800 per unit).
If the amount column is blank, payment is pending.
Amount = price x quantity. Example: 0.80 x 4,800 = Rs 3,840.

## Sample data and privacy

The sample has 4 report days (4, 5, 12 and 13 November 2026, Salem
Branch 1), 111 vehicle entries and 114.57 units in total.

For privacy, the vehicle and amount columns are blurred in the photos,
and vehicle numbers in the data have the last two digits hidden.
The amounts in the sample CSV are not real payment figures. I replaced
them with dummy amounts using price x quantity, so the paid total
(Rs 3,00,133) and pending total (Rs 3,12,283) are only for showing how
the report works.

I checked the P-Sand quantity total for each day against the total
written in the notebook. All 4 days matched: 14.95, 10.40, 19.55 and
11.90 units. This only checks my manual entry. It is not an OCR
accuracy result.

## Tools used

- Python for the web app (only the standard library, so nothing to
  install to run it)
- SQLite and SQL for storing and searching entries
- Pandas for the daily summary in `src/analysis.py`
- Simple rules and regular expressions for reading staff text messages
- Experimental OCR code in `src/ocr/` for trying later

## How to run

```bash
python webapp.py
```

Then open http://127.0.0.1:8000 in the browser. The sample entries
load on the first run.

## Files

- `webapp.py` — the digital report web app
- `src/analysis.py` — daily totals with Pandas
- `src/nlp/parse_message.py` — rule-based staff message parser
- `src/ocr/extract_report.py` — experimental OCR helper, not used for
  the sample data
- `sql/digital_report_queries.sql` — search and total queries
- `data/sample_reports/` — blurred sample report photos
- `data/sample_reports_extracted.csv` — sample entries with dummy amounts
- `reports/` — daily summary, report preview and demo video

## Next steps

First I want to use this for daily reports and collect clean data for
some months. After that I can try better OCR and simple sales reports
for all branches. Forecasting will come only when there is enough data.
