# ReconcilePro — Bank Reconciliation Tool

An interactive bank reconciliation tool built with Streamlit, designed to automate
the matching of bank statements against internal ledger entries.

## Features

- **Auto-matching engine** with 4-tier confidence scoring (Exact → Strong → Probable → Suggested)
- **Multi-currency support** (HKD, USD, EUR, CNY)
- **Interactive dashboard** with reconciliation summary, match breakdown, and ageing analysis
- **Demo mode** with pre-loaded Payoneer APAC sample data (January 2026 scenario)
- **Upload mode** for your own bank statements and ledger files
- **Review Queue** with Approve / Reject workflow for low-confidence matches
- **Export** full reconciliation reports as CSV

## How to Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## Matching Engine

The reconciliation runs in 4 passes, from highest to lowest confidence:

| Tier | Criteria | Confidence |
|------|----------|------------|
| **Exact** | Same amount + same date + matching reference | High |
| **Strong** | Same amount + date within ±3 days | Medium-High |
| **Probable** | Amount within ±0.5% + date within ±5 days | Medium |
| **Suggested** | Amount within ±2% + date within ±7 days | Low |
| **Unmatched** | No match found | — |

Matching is currency-strict: HKD transactions are never matched to USD ones.

## Sample Data

The demo scenario simulates Payoneer's APAC operations for January 2026:
- ~56 bank transactions across HKD, USD, EUR, CNY
- ~65 ledger entries with a realistic mix of exact matches, timing differences, FX rounding, and genuine discrepancies
- Includes common reconciliation challenges: missed bank fees, timing delays, FX rounding, duplicate entries, intercompany transfers

## File Structure

```
bank-reconciliation-tool/
├── app.py                 # Main Streamlit app
├── matching_engine.py     # 4-tier reconciliation algorithm
├── sample_data.py         # Realistic APAC sample data generator
├── styles.py              # Payoneer-inspired CSS and colour constants
├── requirements.txt
├── README.md
└── data/
    ├── sample_bank.csv    # Pre-generated bank statement
    └── sample_ledger.csv  # Pre-generated ledger
```

## Why I Built This

I built this tool as part of my application for the Regional Finance Team at Payoneer
Hong Kong. The role involves bank reconciliation, payment processing, and month-end
closing across APAC entities — so I wanted to demonstrate that I understand the problem
deeply enough to build a working tool to solve it.

## Tech Stack

Python · Streamlit · Pandas · Plotly

---

## About Me

**Arnaud Chacon** — Finance professional with experience in fintech payments (Payplug/BPCE Group),
finance operations (NATO Brussels — Oracle/SAP ERP), and external audit.
Currently relocating to Hong Kong.

- **Email:** arnaudchacon@gmail.com
- **LinkedIn:** https://www.linkedin.com/in/arnaud-chacon
