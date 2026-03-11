"""
Generate realistic sample data for ReconcilePro demo mode.
Simulates a Payoneer APAC finance scenario for January 2026.

Run this script directly to regenerate the CSV files in data/.
"""

import pandas as pd
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Hardcoded realistic APAC bank transactions (60 rows)
# Structured so the matching engine produces interesting results
# ---------------------------------------------------------------------------

# Each tuple: (date, description, reference, currency, amount)
# Matching design:
#   [0-34]  → 35 transactions with exact ledger counterparts
#   [35-42] → 8 transactions with timing differences (bank clears 2-4 days after ledger)
#   [43-46] → 4 transactions with FX/rounding differences
#   [47-49] → 3 transactions matched loosely (Tier 4)
#   [50-55] → 6 genuinely unmatched bank items (bank fees, missing entries, etc.)

BANK_TRANSACTIONS = [
    # ── Exact matches ─────────────────────────────────────────────────────
    # HKD vendor payments
    ("2026-01-02", "PAYMENT TO AWS HONG KONG LTD",          "PO-HK-0087",     "HKD", -45_620.00),
    ("2026-01-03", "RECEIPT FROM ALIBABA CLOUD (HK)",        "INV-2026-0101",  "HKD",  125_000.00),
    ("2026-01-06", "TT INWARD - PAYONEER SG SETTLEMENT",     "WIR-2026-01-06", "HKD",  250_000.00),
    ("2026-01-08", "PAYMENT TO DHL EXPRESS (HK) LTD",        "PO-HK-0089",     "HKD", -12_450.00),
    ("2026-01-09", "IC TRANSFER - PAYONEER SG",               "IC-HK-SG-0109",  "HKD", -350_000.00),
    ("2026-01-13", "RECEIPT FROM TENCENT CLOUD INTL",         "INV-2026-0113",  "HKD",  88_500.00),
    ("2026-01-16", "PAYMENT TO HONG KONG OFFICE LEASE",       "PO-HK-0092",     "HKD", -58_000.00),
    ("2026-01-19", "RECEIPT FROM MEITUAN-DIANPING",           "INV-2026-0119",  "HKD",  33_200.00),
    ("2026-01-20", "PAYMENT TO KPMG HONG KONG",               "PO-HK-0093",     "HKD", -72_500.00),
    ("2026-01-22", "RECEIPT FROM JD.COM HK BRANCH",           "INV-2026-0122",  "HKD",  195_000.00),
    ("2026-01-26", "PAYMENT TO PRUDENTIAL INSURANCE",         "PO-HK-0095",     "HKD", -18_240.00),
    ("2026-01-28", "IC TRANSFER - PAYONEER AU",               "IC-HK-AU-0128",  "HKD", -120_000.00),
    ("2026-01-29", "PAYMENT TO DELOITTE ADVISORY HK",         "PO-HK-0096",     "HKD", -95_000.00),
    ("2026-01-30", "RECEIPT FROM HANG SENG BANK INTEREST",    "INT-2026-0130",  "HKD",   1_240.00),
    # USD payments
    ("2026-01-02", "WIRE TFR TO STRIPE INC (US)",             "WIR-2026-01-02", "USD", -25_000.00),
    ("2026-01-05", "TT INWARD - PAYONEER GLOBAL FUNDING",     "WIR-2026-01-05", "USD",  500_000.00),
    ("2026-01-07", "PAYMENT TO SALESFORCE SINGAPORE",         "PO-SG-0201",     "USD",  -8_400.00),
    ("2026-01-12", "WIRE TFR - PAYROLL USD STAFF",            "PAY-2026-01-12", "USD", -62_300.00),
    ("2026-01-15", "RECEIPT FROM SHOPIFY APAC REVENUE",       "INV-2026-0115",  "USD",  78_500.00),
    ("2026-01-21", "PAYMENT TO GOOGLE CLOUD APAC",            "PO-SG-0204",     "USD", -11_200.00),
    ("2026-01-23", "TT INWARD - LAZADA MARKETPLACE FEE",      "WIR-2026-01-23", "USD",  42_750.00),
    ("2026-01-27", "PAYMENT TO WORKDAY INC",                  "PO-SG-0206",     "USD", -18_500.00),
    # EUR payments
    ("2026-01-06", "WIRE TFR - PAYONEER EU SETTLEMENT",       "WIR-2026-01-06", "EUR",  320_000.00),
    ("2026-01-09", "PAYMENT TO SAP SE LICENSING",             "PO-EU-0301",     "EUR", -34_800.00),
    ("2026-01-13", "RECEIPT FROM KLARNA AB PARTNERSHIP",      "INV-2026-0113",  "EUR",  55_000.00),
    ("2026-01-20", "PAYMENT TO ORACLE IRELAND HQ",            "PO-EU-0303",     "EUR", -28_600.00),
    ("2026-01-23", "WIRE TFR - PAYONEER DE PAYROLL",          "WIR-2026-01-23", "EUR", -41_200.00),
    ("2026-01-27", "RECEIPT FROM ADYEN NV SETTLEMENT",        "INV-2026-0127",  "EUR",  87_300.00),
    # CNY payments
    ("2026-01-05", "TT INWARD - ALIPAY SETTLEMENT HK",        "WIR-2026-01-05", "CNY",  1_250_000.00),
    ("2026-01-08", "PAYMENT TO SHENZHEN OFFICE RENT",         "PO-CN-0401",     "CNY", -145_000.00),
    ("2026-01-14", "PAYMENT TO CHINA MOBILE ENTERPRISE",      "PO-CN-0402",     "CNY",  -8_840.00),
    ("2026-01-19", "TT INWARD - WECHAT PAY DISTRIBUTION",    "WIR-2026-01-19", "CNY",  680_000.00),
    ("2026-01-23", "PAYMENT TO HUAWEI CLOUD CN",              "PO-CN-0403",     "CNY", -56_200.00),
    ("2026-01-28", "PAYMENT TO BEIJING OFFICE UTILITIES",     "PO-CN-0404",     "CNY",  -4_350.00),
    ("2026-01-29", "TT INWARD - UNIONPAY SETTLEMENT",         "WIR-2026-01-29", "CNY",  920_000.00),

    # ── Timing difference matches (bank clears 2–4 days AFTER ledger entry) ──
    # Ledger records earlier; bank clears later. The bank date is what's below.
    ("2026-01-18", "PAYMENT TO WEWORK (HK) LIMITED",          "PO-HK-0088",     "HKD", -24_500.00),   # Ledger: Jan 15
    ("2026-01-15", "PAYMENT TO XERO LIMITED APAC",            "PO-HK-0090",     "HKD",  -8_760.00),   # Ledger: Jan 12
    ("2026-01-21", "PAYMENT TO CATHAY PACIFIC AIRWAYS",       "PO-HK-0094",     "HKD", -31_600.00),   # Ledger: Jan 19
    ("2026-01-25", "RECEIPT FROM STANDARD CHARTERED HK",      "INV-2026-0125",  "HKD",  67_800.00),   # Ledger: Jan 22
    ("2026-01-14", "PAYMENT TO ZENDESK INC (USD)",            "PO-SG-0202",     "USD",  -5_600.00),   # Ledger: Jan 11
    ("2026-01-19", "PAYMENT TO HUBSPOT INC",                  "PO-SG-0203",     "USD", -12_800.00),   # Ledger: Jan 16
    ("2026-01-30", "PAYMENT TO MASTERCARD APAC FEES",         "PO-SG-0207",     "USD",  -9_350.00),   # Ledger: Jan 28
    ("2026-01-16", "PAYMENT TO DEUTSCHE TELEKOM AG",          "PO-EU-0302",     "EUR", -15_400.00),   # Ledger: Jan 13
    ("2026-01-21", "RECEIPT FROM WIRECARD SETTLEMENTS",       "INV-2026-0121",  "CNY",  425_000.00),  # Ledger: Jan 18

    # ── FX rounding / amount tolerance matches ──────────────────────────
    # Bank shows slightly different amount due to FX conversion or bank fee deduction
    ("2026-01-10", "FX CONVERSION - USD TO HKD",              "FX-2026-0110",   "HKD", -78_012.00),  # Ledger: -78,000.00 (rounding)
    ("2026-01-17", "PAYMENT TO ADP PAYROLL SERVICES HK",      "PO-HK-0091",     "HKD", -36_415.50),  # Ledger: -36,400.00 (small diff)
    ("2026-01-24", "TT INWARD - VISA CARD SETTLEMENT",        "WIR-2026-01-24", "USD",  15_073.25),   # Ledger: 15,080.00 (FX diff)
    ("2026-01-26", "RECEIPT FROM PAYPAL APAC LTD",            "INV-2026-0126",  "EUR",  22_189.80),   # Ledger: 22,200.00 (rounding)

    # ── Suggested / loose matches (Tier 4 — needs review) ───────────────
    ("2026-01-11", "WIRE TFR OUTGOING 004421",                "WIR-2026-0111",  "HKD", -44_200.00),  # Ledger ref slightly diff, date ±4d
    ("2026-01-28", "PAYMENT STRIPE SG",                        "STR-2026-0128",  "USD",  -7_820.00),  # Ledger: -7,950.00 (2% diff)
    ("2026-01-25", "IC TFR APAC POOL",                        "IC-POOL-0125",   "EUR", -65_000.00),  # Ledger: -64,500.00, 2 days diff

    # ── Unmatched bank items (no corresponding ledger entry) ────────────
    ("2026-01-07", "BANK CHARGE - MONTHLY SERVICE FEE",       "BC-2026-0107",   "HKD",    -680.00),  # Missed in ledger
    ("2026-01-14", "SWIFT FEE - OUTGOING WIRE",               "SWIFT-2026-0114","HKD",    -450.00),  # Missed in ledger
    ("2026-01-20", "FX CONVERSION FEE",                       "FX-FEE-0120",    "HKD",    -220.00),  # Missed in ledger
    ("2026-01-22", "CHAPS RETURN - UNPAID ITEM REF 8821",     "RET-2026-0122",  "USD",   3_200.00),  # Unexpected return
    ("2026-01-29", "INTEREST EARNED - USD SAVINGS",           "INT-USD-0129",   "USD",     412.50),  # Not yet booked
    ("2026-01-31", "BANK CHARGE - SWIFT MAINTENANCE",         "BC-2026-0131",   "EUR",    -125.00),  # Missed in ledger
]

# ---------------------------------------------------------------------------
# Ledger transactions (65 rows)
# ---------------------------------------------------------------------------
# Matches for exact: same date, same amount, same/similar ref
# Matches for timing: different date (ledger date is earlier)
# Matches for rounding: slightly different amounts
# Unmatched ledger: no bank counterpart yet

LEDGER_TRANSACTIONS = [
    # ── Exact matches (date/amount/ref mirror the bank) ─────────────────
    # HKD
    ("2026-01-02", "AWS Hong Kong Ltd - Cloud Infrastructure Q1", "PO-HK-0087",     "HKD", -45_620.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-03", "Alibaba Cloud HK - Revenue Settlement",       "INV-2026-0101",  "HKD",  125_000.00, "1200 - Accounts Receivable",  "Payoneer HK"),
    ("2026-01-06", "Payoneer SG Intragroup Settlement",           "WIR-2026-01-06", "HKD",  250_000.00, "4500 - Intercompany",         "Payoneer HK"),
    ("2026-01-08", "DHL Express (HK) - Courier Services Jan",     "PO-HK-0089",     "HKD", -12_450.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-09", "Intercompany Transfer to Payoneer SG",        "IC-HK-SG-0109",  "HKD", -350_000.00, "4500 - Intercompany",         "Payoneer HK"),
    ("2026-01-13", "Tencent Cloud International - Jan Revenue",   "INV-2026-0113",  "HKD",  88_500.00,  "1200 - Accounts Receivable",  "Payoneer HK"),
    ("2026-01-16", "HK Central Office Lease - Jan 2026",          "PO-HK-0092",     "HKD", -58_000.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-19", "Meituan-Dianping Partnership Revenue",        "INV-2026-0119",  "HKD",  33_200.00,  "1200 - Accounts Receivable",  "Payoneer HK"),
    ("2026-01-20", "KPMG Advisory Services - Q4 Audit",           "PO-HK-0093",     "HKD", -72_500.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-22", "JD.com HK - Partner Settlement Jan",          "INV-2026-0122",  "HKD",  195_000.00, "1200 - Accounts Receivable",  "Payoneer HK"),
    ("2026-01-26", "Prudential Insurance Group Premium",          "PO-HK-0095",     "HKD", -18_240.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-28", "Intercompany Transfer to Payoneer AU",        "IC-HK-AU-0128",  "HKD", -120_000.00, "4500 - Intercompany",         "Payoneer HK"),
    ("2026-01-29", "Deloitte Advisory (HK) - Consulting Q4",      "PO-HK-0096",     "HKD", -95_000.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-30", "Hang Seng Bank - Deposit Interest",           "INT-2026-0130",  "HKD",   1_240.00,  "1000 - Cash & Equivalents",   "Payoneer HK"),
    # USD
    ("2026-01-02", "Stripe Inc (US) - Payment Processing Fee",    "WIR-2026-01-02", "USD", -25_000.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-05", "Payoneer Global - USD Funding Transfer",      "WIR-2026-01-05", "USD",  500_000.00, "4500 - Intercompany",         "Payoneer HK"),
    ("2026-01-07", "Salesforce Singapore - CRM Annual License",   "PO-SG-0201",     "USD",  -8_400.00,  "2100 - Accounts Payable",     "Payoneer SG"),
    ("2026-01-12", "Staff Payroll - USD Denominated Employees",   "PAY-2026-01-12", "USD", -62_300.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-15", "Shopify APAC - Marketplace Revenue Share",    "INV-2026-0115",  "USD",  78_500.00,  "1200 - Accounts Receivable",  "Payoneer SG"),
    ("2026-01-21", "Google Cloud APAC - Infrastructure Jan",      "PO-SG-0204",     "USD", -11_200.00,  "2100 - Accounts Payable",     "Payoneer SG"),
    ("2026-01-23", "Lazada Marketplace - Commission Revenue",     "WIR-2026-01-23", "USD",  42_750.00,  "1200 - Accounts Receivable",  "Payoneer SG"),
    ("2026-01-27", "Workday Inc - HRIS Subscription Jan",         "PO-SG-0206",     "USD", -18_500.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    # EUR
    ("2026-01-06", "Payoneer EU - Cross-Border Settlement",       "WIR-2026-01-06", "EUR",  320_000.00, "4500 - Intercompany",         "Payoneer HK"),
    ("2026-01-09", "SAP SE - Enterprise License Q1 2026",         "PO-EU-0301",     "EUR", -34_800.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-13", "Klarna AB - BNPL Partnership Revenue",        "INV-2026-0113",  "EUR",  55_000.00,  "1200 - Accounts Receivable",  "Payoneer HK"),
    ("2026-01-20", "Oracle Ireland - Database License Renewal",   "PO-EU-0303",     "EUR", -28_600.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-23", "Payoneer DE - Monthly Payroll Transfer",      "WIR-2026-01-23", "EUR", -41_200.00,  "4500 - Intercompany",         "Payoneer HK"),
    ("2026-01-27", "Adyen NV - Payment Processing Settlement",    "INV-2026-0127",  "EUR",  87_300.00,  "1200 - Accounts Receivable",  "Payoneer HK"),
    # CNY
    ("2026-01-05", "Alipay (HK) - RMB Settlement Transfer",      "WIR-2026-01-05", "CNY",  1_250_000.00,"4500 - Intercompany",        "Payoneer HK"),
    ("2026-01-08", "Shenzhen Nanshan Office - Jan Rent",          "PO-CN-0401",     "CNY", -145_000.00, "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-14", "China Mobile Enterprise - Corp Plan Jan",     "PO-CN-0402",     "CNY",  -8_840.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-19", "WeChat Pay Distribution - Jan Revenue",       "WIR-2026-01-19", "CNY",  680_000.00, "1200 - Accounts Receivable",  "Payoneer HK"),
    ("2026-01-23", "Huawei Cloud CN - Cloud Services Jan",        "PO-CN-0403",     "CNY", -56_200.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-28", "Beijing Office - Utilities & Maintenance",    "PO-CN-0404",     "CNY",  -4_350.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-29", "UnionPay International - Settlement",         "WIR-2026-01-29", "CNY",  920_000.00, "1200 - Accounts Receivable",  "Payoneer HK"),

    # ── Timing difference matches (ledger date is EARLIER, bank clears later) ──
    ("2026-01-15", "WeWork (HK) Ltd - Flex Office Jan 2026",      "PO-HK-0088",     "HKD", -24_500.00,  "2100 - Accounts Payable",     "Payoneer HK"),  # Bank: Jan 18
    ("2026-01-12", "Xero Limited - Accounting SaaS Jan",          "PO-HK-0090",     "HKD",  -8_760.00,  "2100 - Accounts Payable",     "Payoneer HK"),  # Bank: Jan 15
    ("2026-01-19", "Cathay Pacific - Corporate Travel Jan",       "PO-HK-0094",     "HKD", -31_600.00,  "2100 - Accounts Payable",     "Payoneer HK"),  # Bank: Jan 21
    ("2026-01-22", "Standard Chartered HK - Loan Repayment",      "INV-2026-0125",  "HKD",  67_800.00,  "1000 - Cash & Equivalents",   "Payoneer HK"),  # Bank: Jan 25
    ("2026-01-11", "Zendesk Inc - Support Platform License",      "PO-SG-0202",     "USD",  -5_600.00,  "2100 - Accounts Payable",     "Payoneer SG"),  # Bank: Jan 14
    ("2026-01-16", "HubSpot Inc - Marketing Automation",          "PO-SG-0203",     "USD", -12_800.00,  "2100 - Accounts Payable",     "Payoneer SG"),  # Bank: Jan 19
    ("2026-01-28", "Mastercard APAC - Processing Fees Jan",       "PO-SG-0207",     "USD",  -9_350.00,  "2100 - Accounts Payable",     "Payoneer SG"),  # Bank: Jan 30
    ("2026-01-13", "Deutsche Telekom AG - MPLS Circuit Jan",      "PO-EU-0302",     "EUR", -15_400.00,  "2100 - Accounts Payable",     "Payoneer HK"),  # Bank: Jan 16
    ("2026-01-18", "Wirecard Legacy Settlement - CNY Pool",       "INV-2026-0121",  "CNY",  425_000.00, "1000 - Cash & Equivalents",   "Payoneer HK"),  # Bank: Jan 21

    # ── FX rounding / amount tolerance ──────────────────────────────────
    ("2026-01-10", "FX Conversion USD/HKD - Rate 7.812",          "FX-2026-0110",   "HKD", -78_000.00,  "1000 - Cash & Equivalents",   "Payoneer HK"),  # Bank: -78,012 (rounding)
    ("2026-01-17", "ADP Payroll Services - HKD Staff Jan",        "PO-HK-0091",     "HKD", -36_400.00,  "2100 - Accounts Payable",     "Payoneer HK"),  # Bank: -36,415.50
    ("2026-01-24", "Visa Card - Merchant Settlement",             "WIR-2026-01-24", "USD",  15_080.00,  "1200 - Accounts Receivable",  "Payoneer HK"),  # Bank: 15,073.25
    ("2026-01-26", "PayPal APAC Ltd - Merchant Revenue",          "INV-2026-0126",  "EUR",  22_200.00,  "1200 - Accounts Receivable",  "Payoneer HK"),  # Bank: 22,189.80

    # ── Suggested / loose matches ────────────────────────────────────────
    ("2026-01-08", "Outbound Wire Transfer HKD Pool 004421",      "WIR-HK-004421",  "HKD", -44_200.00,  "1000 - Cash & Equivalents",   "Payoneer HK"),  # Bank: Jan 11, ref slight diff
    ("2026-01-28", "Stripe Payments Singapore Pte Ltd",           "STR-SG-0128",    "USD",  -7_950.00,  "2100 - Accounts Payable",     "Payoneer SG"),  # Bank: -7,820 (~2% diff)
    ("2026-01-23", "Intercompany EUR Pool Rebalancing",           "IC-EUR-0123",    "EUR", -64_500.00,  "4500 - Intercompany",         "Payoneer HK"),  # Bank: Jan 25, -65,000

    # ── Unmatched ledger (recorded internally but not yet cleared by bank) ──
    ("2026-01-30", "Microsoft Azure APAC - Cloud Renewal",        "PO-HK-0097",     "HKD", -38_400.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-31", "HKEX Listing Compliance Fees Q1",             "PO-HK-0098",     "HKD", -15_000.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-31", "Payoneer JP - Monthly Intragroup Funding",    "IC-HK-JP-0131",  "HKD", -280_000.00, "4500 - Intercompany",         "Payoneer JP"),
    ("2026-01-29", "Okta Inc - Identity Management License",      "PO-SG-0208",     "USD", -14_200.00,  "2100 - Accounts Payable",     "Payoneer SG"),
    ("2026-01-31", "AWS US-East - Developer Environment",         "PO-SG-0209",     "USD",  -3_850.00,  "2100 - Accounts Payable",     "Payoneer SG"),
    ("2026-01-31", "Slack Technologies - Team Comms Renewal",     "PO-SG-0210",     "USD",  -6_120.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-30", "Société Générale - EUR Fx Hedge Settle",      "PO-EU-0304",     "EUR", -52_000.00,  "1000 - Cash & Equivalents",   "Payoneer HK"),
    ("2026-01-31", "Payoneer AU - End-of-Month Repatriation",     "IC-HK-AU-0131",  "EUR",  95_000.00,  "4500 - Intercompany",         "Payoneer AU"),
    ("2026-01-30", "Tencent Cloud CN - Infrastructure Jan",       "PO-CN-0405",     "CNY", -88_500.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    ("2026-01-31", "China UnionPay - Processing Fee Jan",         "PO-CN-0406",     "CNY", -12_300.00,  "2100 - Accounts Payable",     "Payoneer HK"),
    # Duplicate entry (ledger error — same as PO-HK-0087 exact match)
    ("2026-01-02", "AWS Hong Kong Ltd - Cloud Infrastructure Q1 (DUP)", "PO-HK-0087-D", "HKD", -45_620.00, "2100 - Accounts Payable", "Payoneer HK"),
]


def build_bank_df() -> pd.DataFrame:
    cols = ["date", "description", "reference", "currency", "amount"]
    df = pd.DataFrame(BANK_TRANSACTIONS, columns=cols)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # Compute running balance per currency, starting from reasonable opening balances
    opening = {"HKD": 2_500_000.00, "USD": 800_000.00, "EUR": 650_000.00, "CNY": 3_000_000.00}
    balances = []
    running = opening.copy()
    for _, row in df.iterrows():
        running[row["currency"]] += row["amount"]
        balances.append(round(running[row["currency"]], 2))
    df["balance"] = balances
    df["amount"] = df["amount"].round(2)
    return df


def build_ledger_df() -> pd.DataFrame:
    cols = ["date", "description", "reference", "currency", "amount", "gl_account", "entity"]
    df = pd.DataFrame(LEDGER_TRANSACTIONS, columns=cols)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    df["amount"] = df["amount"].round(2)
    return df


def generate_and_save(output_dir: str = "data") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate sample data, save to CSV, and return DataFrames."""
    Path(output_dir).mkdir(exist_ok=True)

    bank_df = build_bank_df()
    ledger_df = build_ledger_df()

    bank_df.to_csv(f"{output_dir}/sample_bank.csv", index=False, date_format="%Y-%m-%d")
    ledger_df.to_csv(f"{output_dir}/sample_ledger.csv", index=False, date_format="%Y-%m-%d")

    print(f"Generated {len(bank_df)} bank transactions → {output_dir}/sample_bank.csv")
    print(f"Generated {len(ledger_df)} ledger transactions → {output_dir}/sample_ledger.csv")
    return bank_df, ledger_df


if __name__ == "__main__":
    generate_and_save()
