"""
Custom CSS and colour constants for ReconcilePro.
Payoneer-inspired colour scheme.
"""

# Colour palette
COLORS = {
    "primary": "#FF4800",       # Payoneer orange
    "secondary": "#1A1A2E",     # Dark navy
    "background": "#FAFAFA",    # Light grey
    "card": "#FFFFFF",          # White cards
    "success": "#22C55E",       # Green — matched
    "warning": "#F59E0B",       # Amber — review
    "error": "#EF4444",         # Red — unmatched
    "text": "#1A1A2E",          # Dark text
    "muted": "#6B7280",         # Grey text
    "border": "#E5E7EB",        # Light border
    "accent_light": "#FFF3EE",  # Light orange tint
}

# Tier colours for charts
TIER_COLORS = {
    "Exact": "#22C55E",
    "Strong": "#4ADE80",
    "Probable": "#F59E0B",
    "Suggested": "#FB923C",
    "Unmatched": "#EF4444",
}

CURRENCY_COLORS = {
    "HKD": "#FF4800",
    "USD": "#1A1A2E",
    "EUR": "#4F46E5",
    "CNY": "#DC2626",
}


def get_custom_css() -> str:
    return f"""
<style>
    /* ── Global — force dark text everywhere on light background ── */
    html, body {{
        font-family: 'Inter', 'Segoe UI', sans-serif;
        color: {COLORS['text']};
        background-color: {COLORS['background']};
    }}

    /* Catch all Streamlit-generated class names */
    [class*="css"], [class*="st-"] {{
        font-family: 'Inter', 'Segoe UI', sans-serif;
    }}

    /* Force dark text on all common elements */
    p, span, div, label, li, td, th, h1, h2, h3, h4, h5, h6,
    .stMarkdown, .stMarkdown p, .stMarkdown span,
    .stText, .stCaption,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] span,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] strong,
    [data-testid="stMarkdownContainer"] code,
    [data-testid="stCaptionContainer"] p,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    .stRadio label, .stSelectbox label, .stMultiSelect label,
    .stFileUploader label,
    [data-baseweb="tab"] span,
    [data-baseweb="select"] span,
    [data-baseweb="input"] input,
    .stExpander summary, .stExpander p,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span {{
        color: {COLORS['text']} !important;
    }}

    /* Metric label and value */
    [data-testid="stMetricLabel"] > div,
    [data-testid="stMetricLabel"] > div > div,
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricValue"] > div,
    [data-testid="stMetricDelta"] > div {{
        color: {COLORS['text']} !important;
    }}

    /* Caption text */
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {{
        color: {COLORS['muted']} !important;
    }}

    /* Tab labels */
    button[role="tab"] p,
    button[role="tab"] div,
    button[role="tab"] span {{
        color: {COLORS['muted']} !important;
    }}
    button[role="tab"][aria-selected="true"] p,
    button[role="tab"][aria-selected="true"] div,
    button[role="tab"][aria-selected="true"] span {{
        color: {COLORS['primary']} !important;
    }}

    /* Expander header */
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] details summary p {{
        color: {COLORS['text']} !important;
        font-weight: 600;
    }}

    /* Info / success / warning / error boxes */
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span {{
        color: {COLORS['text']} !important;
    }}

    /* Radio button labels */
    .stRadio > div label p,
    .stRadio > div label span {{
        color: {COLORS['text']} !important;
    }}

    /* Multiselect tags */
    [data-baseweb="tag"] span {{
        color: white !important;
    }}

    /* Download button text stays white */
    .stDownloadButton > button,
    .stDownloadButton > button p,
    .stDownloadButton > button span {{
        color: white !important;
    }}

    .stApp {{
        background-color: {COLORS['background']};
    }}

    /* ── Header — white text on dark background ── */
    .reconcile-header {{
        background: linear-gradient(135deg, {COLORS['secondary']} 0%, #16213E 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }}

    .reconcile-header h1,
    .reconcile-header h1 *,
    .reconcile-header div,
    .reconcile-header div *,
    .reconcile-header span,
    .reconcile-header p {{
        color: white !important;
    }}

    .reconcile-header .subtitle {{
        color: #94A3B8 !important;
        font-size: 0.85rem;
        margin-top: 0.25rem;
    }}

    .orange-dot {{
        display: inline-block;
        width: 10px;
        height: 10px;
        background: {COLORS['primary']};
        border-radius: 50%;
        margin-right: 0.5rem;
        animation: pulse 2s infinite;
    }}

    @keyframes pulse {{
        0% {{ opacity: 1; }}
        50% {{ opacity: 0.4; }}
        100% {{ opacity: 1; }}
    }}

    /* ── Mode toggle ── */
    .stRadio > div {{
        flex-direction: row;
        gap: 1rem;
    }}

    /* ── Metric cards ── */
    [data-testid="metric-container"] {{
        background: {COLORS['card']};
        border: 1px solid {COLORS['border']};
        border-radius: 10px;
        padding: 1rem 1.25rem;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }}

    [data-testid="metric-container"] [data-testid="stMetricLabel"] {{
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {COLORS['muted']};
    }}

    [data-testid="metric-container"] [data-testid="stMetricValue"] {{
        font-size: 1.5rem;
        font-weight: 700;
        color: {COLORS['text']};
    }}

    /* ── Section cards ── */
    .section-card {{
        background: {COLORS['card']};
        border: 1px solid {COLORS['border']};
        border-radius: 10px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }}

    .section-title {{
        font-size: 0.85rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: {COLORS['muted']};
        margin-bottom: 0.75rem;
    }}

    /* ── Status badges ── */
    .badge {{
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }}

    .badge-exact    {{ background: #DCFCE7; color: #166534; }}
    .badge-strong   {{ background: #D1FAE5; color: #065F46; }}
    .badge-probable {{ background: #FEF3C7; color: #92400E; }}
    .badge-suggested{{ background: #FFEDD5; color: #9A3412; }}
    .badge-unmatched{{ background: #FEE2E2; color: #991B1B; }}

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {{
        background: {COLORS['card']};
        border-radius: 10px 10px 0 0;
        padding: 0.25rem 0.5rem 0;
        border: 1px solid {COLORS['border']};
        border-bottom: none;
    }}

    .stTabs [data-baseweb="tab"] {{
        font-weight: 600;
        color: {COLORS['muted']};
        padding: 0.5rem 1rem;
    }}

    .stTabs [aria-selected="true"] {{
        color: {COLORS['primary']} !important;
        border-bottom: 2px solid {COLORS['primary']} !important;
    }}

    /* ── Buttons ── */
    .stButton > button {{
        background: {COLORS['primary']};
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.4rem 1rem;
        transition: opacity 0.2s;
    }}

    .stButton > button:hover {{
        background: #E03E00;
        color: white;
        border: none;
    }}

    /* ── Approve/Reject buttons ── */
    .approve-btn button {{
        background: {COLORS['success']} !important;
    }}
    .reject-btn button {{
        background: {COLORS['error']} !important;
    }}

    /* ── Info boxes ── */
    .info-box {{
        background: {COLORS['accent_light']};
        border-left: 4px solid {COLORS['primary']};
        padding: 0.75rem 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.5rem 0;
        font-size: 0.9rem;
        color: {COLORS['text']} !important;
    }}

    .info-box *, .info-box code, .info-box strong, .info-box small {{
        color: {COLORS['text']} !important;
    }}

    /* ── Footer ── */
    .footer {{
        text-align: center;
        padding: 2rem;
        color: {COLORS['muted']};
        font-size: 0.8rem;
        border-top: 1px solid {COLORS['border']};
        margin-top: 2rem;
    }}

    .footer a {{
        color: {COLORS['primary']};
        text-decoration: none;
        font-weight: 600;
    }}

    /* ── Dataframe ── */
    [data-testid="stDataFrame"] {{
        border-radius: 8px;
        overflow: hidden;
    }}

    /* ── Divider ── */
    hr {{
        border: none;
        border-top: 1px solid {COLORS['border']};
        margin: 1.5rem 0;
    }}

    /* ── Upload area ── */
    [data-testid="stFileUploader"] {{
        background: {COLORS['card']};
        border-radius: 10px;
        border: 2px dashed {COLORS['border']};
        padding: 1rem;
    }}

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {{
        background: {COLORS['secondary']};
    }}

    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] label {{
        color: #CBD5E1 !important;
    }}

    /* ── Hide default Streamlit chrome ── */
    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}
    header {{ visibility: hidden; }}
</style>
"""
