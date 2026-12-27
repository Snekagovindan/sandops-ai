# SandOps — Project Notes

## Problem
Daily sales at our Salem sand branch are written by hand in a notebook.
Searching old reports is slow, and pages can be lost.

## What I built first
A small local web app in Python with an SQLite database. I upload the
report photo, enter the rows manually in a review table, and save them.
Then I can search by date, time or vehicle number and see paid and
pending entries.

## What is not done yet
- OCR reading of handwriting is only an experiment. The sample rows
  were entered and checked manually.
- No forecasting. I need some months of clean daily data first.
- Only one branch for now. Stock in/out and other branches come later.

## Next steps
1. Use it for daily reports and fix problems from real use.
2. Add incoming stock, so closing stock can be calculated.
3. Add the other branches.
4. Try OCR on new photos and count how many rows it gets right before
   trusting it.
