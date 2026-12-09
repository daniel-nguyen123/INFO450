# Cleared for Departure? Flight Delays and Cancellations — Great Lakes

**INFO 450 — Course Project, Fall 2026**

**Team:** [Team Member 1], [Team Member 2], [Team Member 3], [Team Member 4]

**Region:** Great Lakes — departures from Chicago O'Hare (ORD), Detroit (DTW), Minneapolis–St. Paul (MSP), and Cleveland (CLE), August 2025 – July 2026.

An exploratory analysis of 60,000 sampled flights from the BTS Reporting Carrier On-Time Performance database, organized by the six CRISP-DM phases, plus a Streamlit app for exploring the cleaned data.

## Repository layout
```
README.md               this file
requirements.txt        Python packages used
project.ipynb           the analysis notebook (Phases 1–6)
app.py                  Streamlit app
data/
  flights_GreatLakes.csv  regional file, unchanged
  carriers.csv            airline lookup
  airports.csv            airport lookup
  flights_clean.csv       cleaned file saved in Phase 3 (read by the app)
figures/                 chart images used in our slides
```

## How to run
Install the packages (once):
```bash
pip install -r requirements.txt
```

Run the notebook top to bottom (it rebuilds `data/flights_clean.csv`):
```bash
jupyter notebook project.ipynb
```

Launch the app from this folder:
```bash
streamlit run app.py
```

The app opens at http://localhost:8501. Use the sidebar to filter by airport, carrier type, airline, date range, and departure hour.

## Headline findings
- O'Hare is the least reliable airport (71.8% on time, 2.9% cancelled); Minneapolis is the most reliable all-around (79.5%, 1.5%).
- Delay is highly concentrated: 60% of flights have no delay, and the worst 10% of flights cause 72% of all delay minutes (Gini = 0.85).
- On-time performance falls from 90% for 5 a.m. departures to 64% at 5 p.m.; December and March were the worst months.
- Weekend flights are only 1.5 minutes later than weekday flights (Cohen's d = 0.02), so the difference does not matter in practice.
