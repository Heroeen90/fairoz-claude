"""
common.py — مكونات مشتركة لجميع صفحات نظام محل فيروز
Shared helpers: styling, auth, formatting
"""

import streamlit as st

# ── Transaction type metadata ──────────────────────────────────────────────
TRANSACTION_TYPES = {
    "SALE":       {"label": "مبيعات",       "emoji": "💰", "color": "#10b981", "is_income": True},
    "PURCHASE":   {"label": "مشتريات",      "emoji": "🛒", "color": "#f59e0b", "is_income": False},
    "EXPENSE":    {"label": "مصروفات",      "emoji": "💸", "color": "#ef4444", "is_income": False},
    "SALARY":     {"label": "راتب",         "emoji": "👤", "color": "#6366f1", "is_income": False},
    "ADVANCE":    {"label": "سلفة",         "emoji": "💳", "color": "#8b5cf6", "is_income": False},
    "WITHDRAWAL": {"label": "سحب مالك",     "emoji": "🏧", "color": "#dc2626", "is_income": False},
}

EXPENSE_CATEGORIES = [
    "كهرباء", "صيانة", "نقل", "أدوات ومستلزمات",
    "إيجار", "مواد تنظيف", "إعلانات", "أخرى"
]

MONTH_NAMES = {
    "01": "يناير",  "02": "فبراير", "03": "مارس",
    "04": "أبريل", "05": "مايو",   "06": "يونيو",
    "07": "يوليو", "08": "أغسطس", "09": "سبتمبر",
    "10": "أكتوبر","11": "نوفمبر", "12": "ديسمبر",
}


# ── Styling ────────────────────────────────────────────────────────────────
def apply_rtl_style():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');

        /* Global font + RTL */
        html, body, [class*="st-"], [class*="css-"] {
            font-family: 'Cairo', sans-serif !important;
        }
        .main                         { direction: rtl; }
        .stApp                        { direction: rtl; }
        [data-testid="stSidebar"]     { direction: rtl; }
        [data-testid="stSidebarNav"]  { direction: rtl; }
        section[data-testid="stSidebarContent"] { direction: rtl; }

        /* Inputs RTL */
        input, textarea, .stSelectbox div[data-baseweb] {
            direction: rtl !important;
            text-align: right !important;
        }

        /* Metric label/value */
        [data-testid="stMetricLabel"] { direction: rtl; text-align: center; }
        [data-testid="stMetricValue"] { direction: rtl; text-align: center; }

        /* Header */
        h1, h2, h3, h4, p, label { direction: rtl; }

        /* Expander */
        .streamlit-expanderHeader { direction: rtl; }

        /* Buttons */
        .stButton > button {
            border-radius: 10px;
            font-family: 'Cairo', sans-serif !important;
            font-weight: 600;
        }

        /* Cards */
        .f-card {
            background: white;
            border-radius: 14px;
            padding: 18px 20px;
            margin-bottom: 12px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.07);
            direction: rtl;
        }
        .f-card.green  { border-right: 5px solid #10b981; }
        .f-card.red    { border-right: 5px solid #ef4444; }
        .f-card.blue   { border-right: 5px solid #6366f1; }
        .f-card.orange { border-right: 5px solid #f59e0b; }
        .f-card.purple { border-right: 5px solid #8b5cf6; }

        /* Transaction row */
        .tx-row {
            background: #f8fafc;
            border-radius: 10px;
            padding: 10px 14px;
            margin: 5px 0;
            border-right: 4px solid #6366f1;
            direction: rtl;
            font-size: 0.95em;
        }

        /* Alert pill */
        .alert-pill {
            display: inline-block;
            padding: 3px 12px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: 600;
        }

        /* Summary row */
        .sum-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 8px 0;
            border-bottom: 1px solid #f1f5f9;
            direction: rtl;
        }

        /* Logo area */
        .store-logo {
            background: linear-gradient(135deg, #6366f1, #8b5cf6);
            border-radius: 20px;
            padding: 30px;
            text-align: center;
            color: white;
            margin-bottom: 25px;
        }

        /* Hide default Streamlit footer */
        footer { visibility: hidden; }
        #MainMenu { visibility: hidden; }

        /* Sidebar pages list */
        [data-testid="stSidebarNavItems"] {
            direction: rtl;
        }
        [data-testid="stSidebarNavItems"] li {
            direction: rtl;
        }
    </style>
    """, unsafe_allow_html=True)


# ── Auth ──────────────────────────────────────────────────────────────────
def require_auth():
    """Call at the top of every page. Halts if not authenticated."""
    if not st.session_state.get("authenticated", False):
        st.error("⚠️ يجب تسجيل الدخول أولاً. الرجاء العودة للصفحة الرئيسية.")
        st.stop()


# ── Formatting helpers ────────────────────────────────────────────────────
def fmt(amount, currency="د.ع"):
    """Format number as Iraqi Dinar."""
    if amount is None:
        return f"0 {currency}"
    return f"{amount:,.0f} {currency}"


def colored_amount(amount, positive_is_good=True):
    """HTML-colored amount string."""
    if amount is None:
        amount = 0
    if amount >= 0:
        color = "#10b981" if positive_is_good else "#ef4444"
        sign = "+"
    else:
        color = "#ef4444" if positive_is_good else "#10b981"
        sign = ""
    return f'<span style="color:{color};font-weight:700;">{sign}{amount:,.0f} د.ع</span>'


def tx_badge_html(tx_type):
    """Colored badge HTML for a transaction type."""
    t = TRANSACTION_TYPES.get(tx_type, {})
    emoji = t.get("emoji", "📌")
    label = t.get("label", tx_type)
    color = t.get("color", "#6366f1")
    return (
        f'<span style="background:{color}20;color:{color};'
        f'padding:3px 10px;border-radius:12px;font-size:0.82em;font-weight:700;">'
        f'{emoji} {label}</span>'
    )


def logout_button():
    """Consistent logout button in sidebar."""
    st.sidebar.divider()
    if st.sidebar.button("🚪 تسجيل الخروج", use_container_width=True):
        st.session_state.authenticated = False
        st.rerun()
