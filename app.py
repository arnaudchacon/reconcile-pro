"""
ReconcilePro — Bank Reconciliation Tool
Built by Arnaud Chacon as a portfolio piece for Payoneer Hong Kong.

Run: streamlit run app.py
"""

from __future__ import annotations

import io
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from sample_data import build_bank_df, build_ledger_df
from matching_engine import (
    reconcile, validate_bank_df, validate_ledger_df,
    ReconciliationResult, TIER_ORDER, TIER_UNMATCHED,
    TIER_EXACT, TIER_STRONG, TIER_PROBABLE, TIER_SUGGESTED,
)
from styles import get_custom_css, COLORS, TIER_COLORS, CURRENCY_COLORS

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ReconcilePro — Bank Reconciliation",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(get_custom_css(), unsafe_allow_html=True)


# ── Currency formatting ───────────────────────────────────────────────────────
CCY_SYMBOLS = {"HKD": "HK$", "USD": "US$", "EUR": "€", "CNY": "¥"}

def fmt_amount(amount: float, currency: str = "HKD") -> str:
    symbol = CCY_SYMBOLS.get(currency, currency + " ")
    if amount < 0:
        return f"-{symbol}{abs(amount):,.2f}"
    return f"{symbol}{amount:,.2f}"

def fmt_currency(amount: float, currency: str) -> str:
    return fmt_amount(amount, currency)


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="reconcile-header">
    <div>
        <h1>🔄 ReconcilePro</h1>
        <div class="subtitle">Automated Bank Reconciliation Tool &nbsp;·&nbsp; APAC Finance Edition</div>
    </div>
    <div style="text-align:right; color:#94A3B8; font-size:0.8rem;">
        <div style="font-weight:600; color:#FF4800; font-size:0.95rem;">Payoneer Hong Kong</div>
        Built by <strong style="color:white;">Arnaud Chacon</strong><br>
        Regional Finance Team — Portfolio Demo
    </div>
</div>
""", unsafe_allow_html=True)


# ── Mode selector ─────────────────────────────────────────────────────────────
mode = st.radio(
    "",
    ["Demo Mode  (pre-loaded APAC data)", "Upload Your Files"],
    horizontal=True,
    label_visibility="collapsed",
)
is_demo = mode.startswith("Demo")

st.markdown("<hr>", unsafe_allow_html=True)


# ── Data loading ──────────────────────────────────────────────────────────────
@st.cache_data
def load_demo_data():
    bank   = build_bank_df()
    ledger = build_ledger_df()
    return bank, ledger


def load_uploaded(bank_file, ledger_file) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    errors = []
    try:
        bank_df = pd.read_csv(bank_file)
        bank_df["amount"] = pd.to_numeric(bank_df["amount"], errors="coerce")
        errs = validate_bank_df(bank_df)
        if errs:
            errors += [f"Bank file: {e}" for e in errs]
    except Exception as ex:
        errors.append(f"Bank file could not be parsed: {ex}")
        bank_df = pd.DataFrame()

    try:
        ledger_df = pd.read_csv(ledger_file)
        ledger_df["amount"] = pd.to_numeric(ledger_df["amount"], errors="coerce")
        errs = validate_ledger_df(ledger_df)
        if errs:
            errors += [f"Ledger file: {e}" for e in errs]
    except Exception as ex:
        errors.append(f"Ledger file could not be parsed: {ex}")
        ledger_df = pd.DataFrame()

    return bank_df, ledger_df, errors


# ── Session state for review queue ────────────────────────────────────────────
if "approved_reviews" not in st.session_state:
    st.session_state.approved_reviews = set()
if "rejected_reviews" not in st.session_state:
    st.session_state.rejected_reviews = set()
if "result" not in st.session_state:
    st.session_state.result = None
if "data_source" not in st.session_state:
    st.session_state.data_source = None


# ── Get or compute result ─────────────────────────────────────────────────────
result: ReconciliationResult | None = None
errors: list[str] = []

if is_demo:
    if st.session_state.data_source != "demo" or st.session_state.result is None:
        bank_df, ledger_df = load_demo_data()
        st.session_state.result = reconcile(bank_df, ledger_df)
        st.session_state.data_source = "demo"
        st.session_state.approved_reviews = set()
        st.session_state.rejected_reviews = set()
    result = st.session_state.result

else:  # Upload mode
    col_u1, col_u2 = st.columns(2)
    with col_u1:
        st.markdown("#### Bank Statement CSV")
        st.markdown("""
<div class="info-box">
Required columns: <code>date</code>, <code>description</code>, <code>reference</code>,
<code>currency</code>, <code>amount</code><br>
<small>Amounts: negative = outflow, positive = inflow. Currency codes: HKD, USD, EUR, CNY.</small>
</div>
""", unsafe_allow_html=True)
        bank_file = st.file_uploader("Upload Bank Statement", type=["csv"], key="bank_upload",
                                      label_visibility="collapsed")

    with col_u2:
        st.markdown("#### Internal Ledger CSV")
        st.markdown("""
<div class="info-box">
Required columns: <code>date</code>, <code>description</code>, <code>reference</code>,
<code>currency</code>, <code>amount</code><br>
<small>Optional: <code>gl_account</code>, <code>entity</code></small>
</div>
""", unsafe_allow_html=True)
        ledger_file = st.file_uploader("Upload Ledger", type=["csv"], key="ledger_upload",
                                        label_visibility="collapsed")

    if bank_file and ledger_file:
        bank_df, ledger_df, errors = load_uploaded(bank_file, ledger_file)
        if not errors:
            if st.session_state.data_source != "upload" or st.session_state.result is None:
                st.session_state.result = reconcile(bank_df, ledger_df)
                st.session_state.data_source = "upload"
                st.session_state.approved_reviews = set()
                st.session_state.rejected_reviews = set()
            result = st.session_state.result
    elif bank_file or ledger_file:
        st.info("Please upload both files to run the reconciliation.")
    else:
        st.markdown("""
<div class="info-box">
Upload your bank statement and internal ledger CSV files above to start reconciliation.
Switch to <strong>Demo Mode</strong> to see a fully loaded example with Payoneer APAC sample data.
</div>
""", unsafe_allow_html=True)

if errors:
    for e in errors:
        st.error(f"**Error:** {e}")

if result is None:
    st.markdown("---")
    _b, _l = load_demo_data()
    st.markdown("""
### Sample CSV Format
**Bank Statement** (`date`, `description`, `reference`, `currency`, `amount`, `balance`)
""")
    st.dataframe(_b.head(5), use_container_width=True, hide_index=True)
    st.markdown("**Ledger** (`date`, `description`, `reference`, `currency`, `amount`, `gl_account`, `entity`)")
    st.dataframe(_l.head(5), use_container_width=True, hide_index=True)
    st.stop()


# ─────────────────────────────────────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

if is_demo:
    st.markdown(
        '<div class="info-box">📊 <strong>Demo Mode</strong> — Viewing Payoneer APAC January 2026 sample data '
        '(realistic bank statement vs. internal ledger scenario)</div>',
        unsafe_allow_html=True,
    )

# ── Summary metrics ───────────────────────────────────────────────────────────
st.markdown("### Reconciliation Summary")

bank_totals   = result.bank_total_by_currency()
ledger_totals = result.ledger_total_by_currency()
match_rate    = result.match_rate_by_count()
match_val     = result.match_rate_by_value()
tier_counts   = result.tier_counts()
net_diffs     = result.net_diff_by_currency()

# Show overall USD-equivalent-like summary with per-currency breakdown below
# Use HKD as primary display (largest volume in demo)
primary_ccy = max(bank_totals, key=lambda c: abs(bank_totals[c])) if bank_totals else "HKD"

net_diff_primary = net_diffs.get(primary_ccy, 0)
diff_delta = f"{fmt_amount(net_diff_primary, primary_ccy)} ({primary_ccy})"
diff_color = "normal" if abs(net_diff_primary) < 1000 else "inverse"

m1, m2, m3, m4 = st.columns(4)
m1.metric(
    "Bank Transactions",
    f"{result.total_bank()}",
    delta=f"{len(result.unmatched_bank)} unmatched",
    delta_color="inverse" if len(result.unmatched_bank) > 0 else "normal",
)
m2.metric(
    "Ledger Entries",
    f"{result.total_ledger()}",
    delta=f"{len(result.unmatched_ledger)} unmatched",
    delta_color="inverse" if len(result.unmatched_ledger) > 0 else "normal",
)
m3.metric(
    "Match Rate (Count)",
    f"{match_rate:.1f}%",
    delta=f"{match_val:.1f}% by value",
)
m4.metric(
    "Matched Pairs",
    f"{result.match_count()}",
    delta=f"Exact: {tier_counts[TIER_EXACT]} | Strong: {tier_counts[TIER_STRONG]}",
)

st.markdown("<br>", unsafe_allow_html=True)

# Currency balance cards
st.markdown("#### Balance by Currency")
currencies = sorted(set(bank_totals) | set(ledger_totals))
cols = st.columns(len(currencies))
for col, ccy in zip(cols, currencies):
    b_val = bank_totals.get(ccy, 0)
    l_val = ledger_totals.get(ccy, 0)
    diff  = net_diffs.get(ccy, 0)
    col.metric(
        label=ccy,
        value=fmt_amount(b_val, ccy),
        delta=f"Ledger: {fmt_amount(l_val, ccy)} | Diff: {fmt_amount(diff, ccy)}",
        delta_color="normal" if abs(diff) < 1 else "inverse",
    )

st.markdown("<hr>", unsafe_allow_html=True)

# ── Charts row ────────────────────────────────────────────────────────────────
st.markdown("### Analytics")
ch1, ch2 = st.columns([1, 1])

with ch1:
    # Donut chart: tier breakdown
    labels = []
    values = []
    colors_list = []
    for tier in TIER_ORDER:
        count = tier_counts[tier]
        if count > 0:
            labels.append(tier)
            values.append(count)
            colors_list.append(TIER_COLORS[tier])

    fig_donut = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.62,
        marker=dict(colors=colors_list, line=dict(color="#FAFAFA", width=2)),
        textinfo="label+percent",
        textfont=dict(size=12),
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
    ))
    fig_donut.add_annotation(
        text=f"<b>{match_rate:.0f}%</b><br><span style='font-size:11px'>matched</span>",
        x=0.5, y=0.5, font=dict(size=18, color=COLORS["text"]),
        showarrow=False, align="center",
    )
    fig_donut.update_layout(
        title=dict(text="Match Tier Breakdown", font=dict(size=14, color=COLORS["muted"]), x=0.01),
        showlegend=True,
        legend=dict(orientation="v", x=1.02, y=0.5, font=dict(size=11)),
        margin=dict(l=0, r=120, t=40, b=0),
        height=300,
        paper_bgcolor="white",
        plot_bgcolor="white",
    )
    st.plotly_chart(fig_donut, use_container_width=True)

with ch2:
    # Stacked bar: matched vs unmatched by currency
    ccy_matched   = {c: 0 for c in currencies}
    ccy_unmatched = {c: 0 for c in currencies}

    for m in result.matched:
        ccy_matched[m.currency] = ccy_matched.get(m.currency, 0) + 1

    for _, row in result.unmatched_bank.iterrows():
        ccy_unmatched[row["currency"]] = ccy_unmatched.get(row["currency"], 0) + 1

    fig_bar = go.Figure()
    fig_bar.add_trace(go.Bar(
        name="Matched",
        x=currencies,
        y=[ccy_matched.get(c, 0) for c in currencies],
        marker_color=COLORS["success"],
        text=[ccy_matched.get(c, 0) for c in currencies],
        textposition="inside",
    ))
    fig_bar.add_trace(go.Bar(
        name="Unmatched",
        x=currencies,
        y=[ccy_unmatched.get(c, 0) for c in currencies],
        marker_color=COLORS["error"],
        text=[ccy_unmatched.get(c, 0) for c in currencies],
        textposition="inside",
    ))
    fig_bar.update_layout(
        barmode="stack",
        title=dict(text="Currency Breakdown (Transaction Count)", font=dict(size=14, color=COLORS["muted"]), x=0.01),
        xaxis=dict(title=""),
        yaxis=dict(title="# Transactions", gridcolor="#F3F4F6"),
        legend=dict(orientation="h", y=1.12),
        margin=dict(l=0, r=0, t=50, b=0),
        height=300,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=COLORS["text"]),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# ── Ageing chart ──────────────────────────────────────────────────────────────
today = pd.Timestamp("2026-01-31")  # End of period

if not result.unmatched_bank.empty or not result.unmatched_ledger.empty:
    all_unmatched = pd.concat([
        result.unmatched_bank.assign(source="Bank"),
        result.unmatched_ledger.assign(source="Ledger"),
    ], ignore_index=True)
    all_unmatched["date"] = pd.to_datetime(all_unmatched["date"])
    all_unmatched["age_days"] = (today - all_unmatched["date"]).dt.days.clip(lower=0)

    bins   = [0, 7, 14, 30, 9999]
    labels = ["0–7 days", "8–14 days", "15–30 days", "30+ days"]
    all_unmatched["age_bucket"] = pd.cut(all_unmatched["age_days"], bins=bins, labels=labels, right=True)

    age_summary = all_unmatched.groupby(["age_bucket", "source"], observed=True).agg(
        count=("amount", "count"),
        total_abs=("amount", lambda x: x.abs().sum()),
    ).reset_index()

    fig_age = go.Figure()
    for source, color in [("Bank", COLORS["error"]), ("Ledger", COLORS["warning"])]:
        sub = age_summary[age_summary["source"] == source]
        fig_age.add_trace(go.Bar(
            name=f"Unmatched {source}",
            x=sub["age_bucket"].astype(str),
            y=sub["count"],
            marker_color=color,
            text=sub["count"],
            textposition="outside",
        ))
    fig_age.update_layout(
        barmode="group",
        title=dict(text="Ageing of Unmatched Items", font=dict(size=14, color=COLORS["muted"]), x=0.01),
        xaxis=dict(title="Age Bucket", categoryorder="array", categoryarray=labels),
        yaxis=dict(title="# Unmatched Transactions", gridcolor="#F3F4F6"),
        legend=dict(orientation="h", y=1.12),
        margin=dict(l=0, r=0, t=50, b=0),
        height=260,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=COLORS["text"]),
    )
    st.plotly_chart(fig_age, use_container_width=True)

# ── Top discrepancies ─────────────────────────────────────────────────────────
if not result.unmatched_bank.empty or not result.unmatched_ledger.empty:
    st.markdown("#### Top Discrepancies")
    all_disc = pd.concat([
        result.unmatched_bank.assign(source="Unmatched Bank"),
        result.unmatched_ledger.assign(source="Unmatched Ledger"),
    ], ignore_index=True)
    all_disc["abs_amount"] = all_disc["amount"].abs()
    top5 = all_disc.nlargest(8, "abs_amount")[
        ["source", "date", "currency", "amount", "description", "reference"]
    ].copy()
    top5["date"] = pd.to_datetime(top5["date"]).dt.strftime("%d %b %Y")
    top5["amount"] = top5.apply(lambda r: fmt_amount(r["amount"], r["currency"]), axis=1)
    top5 = top5.rename(columns={
        "source": "Source", "date": "Date", "currency": "CCY",
        "amount": "Amount", "description": "Description", "reference": "Reference"
    })
    st.dataframe(top5, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# DETAIL TABS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("### Transaction Detail")

tab_matched, tab_bank, tab_ledger, tab_review, tab_export = st.tabs([
    f"✅ Matched ({result.match_count()})",
    f"🔴 Unmatched Bank ({len(result.unmatched_bank)})",
    f"🟡 Unmatched Ledger ({len(result.unmatched_ledger)})",
    f"🔍 Review Queue ({tier_counts[TIER_PROBABLE] + tier_counts[TIER_SUGGESTED]})",
    "📥 Export",
])


# ── Tab 1: Matched transactions ───────────────────────────────────────────────
with tab_matched:
    matched_df = result.matched_df()
    if matched_df.empty:
        st.info("No matched transactions.")
    else:
        # Tier filter
        available_tiers = sorted(matched_df["Tier"].unique(), key=lambda t: TIER_ORDER.index(t) if t in TIER_ORDER else 99)
        selected_tiers = st.multiselect(
            "Filter by tier",
            options=available_tiers,
            default=available_tiers,
            key="tier_filter",
        )
        filtered = matched_df[matched_df["Tier"].isin(selected_tiers)]

        # Format amounts
        def format_matched_row(df: pd.DataFrame) -> pd.DataFrame:
            df = df.copy()
            df["Bank Amount"]   = df.apply(lambda r: fmt_amount(r["Bank Amount"], r["Currency"]), axis=1)
            df["Ledger Amount"] = df.apply(lambda r: fmt_amount(r["Ledger Amount"], r["Currency"]), axis=1)
            df["Amount Diff"]   = df.apply(lambda r: fmt_amount(r["Amount Diff"], r["Currency"]), axis=1)
            return df

        display = format_matched_row(filtered)
        cols_show = [
            "Bank Date", "Bank Reference", "Bank Amount",
            "Currency",
            "Ledger Date", "Ledger Reference", "Ledger Amount",
            "Amount Diff", "Date Diff (days)", "Tier", "Confidence",
        ]
        st.dataframe(display[cols_show], use_container_width=True, hide_index=True)
        st.caption(f"Showing {len(filtered)} of {len(matched_df)} matched pairs")


# ── Tab 2: Unmatched bank ─────────────────────────────────────────────────────
with tab_bank:
    if result.unmatched_bank.empty:
        st.success("All bank transactions have been matched.")
    else:
        df = result.unmatched_bank.copy()
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%d %b %Y")
        df["age_days"] = (today - pd.to_datetime(result.unmatched_bank["date"])).dt.days.clip(lower=0).values
        df["formatted_amount"] = result.unmatched_bank.apply(
            lambda r: fmt_amount(r["amount"], r["currency"]), axis=1
        )
        display = df[["date", "reference", "description", "currency", "formatted_amount", "age_days"]].rename(columns={
            "date": "Bank Date", "reference": "Reference", "description": "Description",
            "currency": "CCY", "formatted_amount": "Amount", "age_days": "Age (days)",
        })
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.caption(
            f"{len(result.unmatched_bank)} unmatched bank items — "
            "These represent transactions on the bank statement with no corresponding ledger entry."
        )


# ── Tab 3: Unmatched ledger ───────────────────────────────────────────────────
with tab_ledger:
    if result.unmatched_ledger.empty:
        st.success("All ledger entries have been matched.")
    else:
        df = result.unmatched_ledger.copy()
        df_dates = pd.to_datetime(result.unmatched_ledger["date"])
        df["date"] = df_dates.dt.strftime("%d %b %Y")
        df["age_days"] = (today - df_dates).dt.days.clip(lower=0).values
        df["formatted_amount"] = result.unmatched_ledger.apply(
            lambda r: fmt_amount(r["amount"], r["currency"]), axis=1
        )
        has_entity = "entity" in df.columns
        has_gl     = "gl_account" in df.columns
        base_cols  = ["date", "reference", "description", "currency", "formatted_amount", "age_days"]
        col_renames = {
            "date": "Ledger Date", "reference": "Reference", "description": "Description",
            "currency": "CCY", "formatted_amount": "Amount", "age_days": "Age (days)",
        }
        if has_gl:
            base_cols.append("gl_account")
            col_renames["gl_account"] = "GL Account"
        if has_entity:
            base_cols.append("entity")
            col_renames["entity"] = "Entity"

        display = df[base_cols].rename(columns=col_renames)
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.caption(
            f"{len(result.unmatched_ledger)} unmatched ledger items — "
            "These are recorded internally but have not yet appeared on the bank statement."
        )


# ── Tab 4: Review Queue ───────────────────────────────────────────────────────
with tab_review:
    review_df = result.review_queue_df()

    if review_df.empty:
        st.success("No items require manual review.")
    else:
        n_review = len(review_df)
        n_approved = len([i for i in st.session_state.approved_reviews if i < n_review])
        n_rejected = len([i for i in st.session_state.rejected_reviews if i < n_review])
        n_pending  = n_review - n_approved - n_rejected

        r1, r2, r3 = st.columns(3)
        r1.metric("Total for Review", n_review)
        r2.metric("Approved", n_approved, delta_color="normal")
        r3.metric("Rejected", n_rejected, delta_color="inverse")

        st.markdown("""
<div class="info-box">
<strong>Review Queue</strong> — These matches were found by the engine but require human confirmation.
Tier 3 (Probable) items have small amount differences due to FX rounding or bank fees.
Tier 4 (Suggested) items have larger discrepancies and need closer investigation.
</div>
""", unsafe_allow_html=True)

        for _, row in review_df.iterrows():
            idx = int(row["_idx"])
            is_approved = idx in st.session_state.approved_reviews
            is_rejected = idx in st.session_state.rejected_reviews
            status_icon = "✅" if is_approved else ("❌" if is_rejected else "🔍")
            tier_badge  = "🟡" if row["Tier"] == TIER_PROBABLE else "🟠"

            with st.expander(
                f"{status_icon} {tier_badge} {row['Tier'].upper()} — "
                f"Bank: {row['Bank Reference']} ↔ Ledger: {row['Ledger Reference']} "
                f"({row['Currency']} {row['Bank Amount']:,.2f})",
                expanded=not (is_approved or is_rejected),
            ):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Bank Transaction**")
                    st.markdown(f"- **Date:** {row['Bank Date']}")
                    st.markdown(f"- **Reference:** `{row['Bank Reference']}`")
                    st.markdown(f"- **Amount:** {fmt_amount(row['Bank Amount'], row['Currency'])}")

                with c2:
                    st.markdown("**Ledger Entry**")
                    st.markdown(f"- **Date:** {row['Ledger Date']}")
                    st.markdown(f"- **Reference:** `{row['Ledger Reference']}`")
                    st.markdown(f"- **Amount:** {fmt_amount(row['Ledger Amount'], row['Currency'])}")

                st.markdown(f"**Difference:** {fmt_amount(row['Amount Diff'], row['Currency'])} | "
                            f"**Date gap:** {row['Date Diff (days)']} day(s) | "
                            f"**Confidence:** {row['Confidence']}")
                if row["Notes"]:
                    st.caption(f"Engine note: {row['Notes']}")

                if not is_approved and not is_rejected:
                    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
                    with btn_col1:
                        if st.button("✅ Approve", key=f"approve_{idx}"):
                            st.session_state.approved_reviews.add(idx)
                            st.session_state.rejected_reviews.discard(idx)
                            st.rerun()
                    with btn_col2:
                        if st.button("❌ Reject", key=f"reject_{idx}"):
                            st.session_state.rejected_reviews.add(idx)
                            st.session_state.approved_reviews.discard(idx)
                            st.rerun()
                elif is_approved:
                    st.success("Match approved — will be included in reconciliation report.")
                    if st.button("↩ Undo Approval", key=f"undo_approve_{idx}"):
                        st.session_state.approved_reviews.discard(idx)
                        st.rerun()
                else:
                    st.error("Match rejected — items moved back to unmatched queue.")
                    if st.button("↩ Undo Rejection", key=f"undo_reject_{idx}"):
                        st.session_state.rejected_reviews.discard(idx)
                        st.rerun()


# ── Tab 5: Export ─────────────────────────────────────────────────────────────
with tab_export:
    st.markdown("#### Download Reconciliation Report")
    st.markdown("""
<div class="info-box">
The export includes all matched pairs, unmatched bank items, and unmatched ledger items
in a single CSV file — ready for audit trail, ERP upload, or further analysis in Excel.
</div>
""", unsafe_allow_html=True)

    export_df = result.export_df()

    # Preview
    st.dataframe(export_df.head(10), use_container_width=True, hide_index=True)
    st.caption(f"Preview — {len(export_df)} total rows in export")

    # Download button
    csv_buffer = io.StringIO()
    export_df.to_csv(csv_buffer, index=False)
    st.download_button(
        label="📥 Download Full Reconciliation Report (CSV)",
        data=csv_buffer.getvalue().encode("utf-8"),
        file_name="reconciliation_report_Jan2026.csv",
        mime="text/csv",
    )

    # Also offer raw bank/ledger downloads
    st.markdown("---")
    st.markdown("**Download Source Data:**")
    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        buf = io.StringIO()
        result.bank_df.to_csv(buf, index=False)
        st.download_button(
            "📋 Bank Statement (CSV)",
            buf.getvalue().encode(),
            file_name="bank_statement.csv",
            mime="text/csv",
        )
    with col_dl2:
        buf2 = io.StringIO()
        result.ledger_df.to_csv(buf2, index=False)
        st.download_button(
            "📋 Internal Ledger (CSV)",
            buf2.getvalue().encode(),
            file_name="internal_ledger.csv",
            mime="text/csv",
        )


# ─────────────────────────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="footer">
    <strong>ReconcilePro</strong> — Bank Reconciliation Tool &nbsp;·&nbsp;
    Built by <strong>Arnaud Chacon</strong> as a portfolio demonstration for the
    Regional Finance Team at <strong>Payoneer Hong Kong</strong><br>
    <br>
    Finance Operations · Fintech Payments · Bank Reconciliation · APAC Multi-Currency<br>
    <br>
    <a href="mailto:arnaudchacon@gmail.com">arnaudchacon@gmail.com</a>
    &nbsp;·&nbsp;
    <a href="https://www.linkedin.com/in/arnaud-chacon" target="_blank">LinkedIn</a>
</div>
""", unsafe_allow_html=True)
