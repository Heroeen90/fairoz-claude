"""
app.py — الصفحة الرئيسية وتسجيل الدخول
Fairoz Store Management System — Entry Point
"""

import streamlit as st
from datetime import date

# ── Bootstrap ─────────────────────────────────────────────────────────────
from db import init_db, get_setting, get_summary, get_transactions, get_incomplete_days, get_debts
from common import apply_rtl_style, fmt, TRANSACTION_TYPES

init_db()

st.set_page_config(
    page_title="محل فيروز 🏪",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="auto",
)
apply_rtl_style()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False


# ══════════════════════════════ LOGIN ════════════════════════════════════

def show_login():
    _, col, _ = st.columns([1, 2, 1])
    with col:
        st.markdown("""
        <div class="store-logo">
            <div style="font-size:4em;">🏪</div>
            <h1 style="color:white;margin:8px 0 4px;">محل فيروز</h1>
            <p style="opacity:.85;margin:0;font-size:1.1em;">نظام إدارة المحل — Fairoz Store</p>
        </div>
        """, unsafe_allow_html=True)

        with st.container():
            st.markdown("### 🔐 تسجيل الدخول")
            pin = st.text_input(
                "الرقم السري",
                type="password",
                placeholder="أدخل الـ PIN الخاص بك",
                max_chars=20,
                label_visibility="collapsed",
            )
            enter = st.button("🚀 دخول", use_container_width=True, type="primary")

            if enter or (pin and len(pin) >= 4):
                if enter:
                    stored = get_setting("pin", "1234")
                    if pin == stored:
                        st.session_state.authenticated = True
                        st.rerun()
                    else:
                        st.error("❌ الرقم السري غير صحيح")

        st.markdown("""
        <div style="text-align:center;margin-top:20px;color:#94a3b8;font-size:.9em;">
            <p>💡 الرقم السري الافتراضي: <strong>1234</strong></p>
            <p>يمكن تغييره من صفحة ⚙️ الإعدادات</p>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════ HOME ═════════════════════════════════════

def show_home():
    today     = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()
    owner     = get_setting("owner_name", "تحسين")

    # ── Header ────────────────────────────────────────────────────────────
    col_h, col_date = st.columns([3, 1])
    with col_h:
        st.markdown(f"## 🏪 أهلاً {owner}! مرحباً بك في نظام محل فيروز")
    with col_date:
        st.markdown(f"<p style='text-align:left;color:#64748b;padding-top:12px;'>"
                    f"📅 {date.today().strftime('%d / %m / %Y')}</p>",
                    unsafe_allow_html=True)

    st.divider()

    # ── Today metrics ──────────────────────────────────────────────────────
    st.subheader("📊 ملخص اليوم")
    summary = get_summary(today, today)
    sales       = summary.get("SALE", 0)
    purchases   = summary.get("PURCHASE", 0)
    expenses    = summary.get("EXPENSE", 0)
    salaries    = summary.get("SALARY", 0)
    advances    = summary.get("ADVANCE", 0)
    withdrawals = summary.get("WITHDRAWAL", 0)
    total_out   = purchases + expenses + salaries + advances + withdrawals
    net         = sales - total_out

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 مبيعات اليوم",       fmt(sales))
    c2.metric("💸 إجمالي الخروج",       fmt(total_out))
    c3.metric("📈 صافي اليوم",          fmt(net),
              delta="ربح ✅" if net > 0 else ("صفر" if net == 0 else "خسارة ⚠️"))
    c4.metric("📅 أيام هذا الشهر",
              date.today().day)

    st.divider()

    # ── Alerts ────────────────────────────────────────────────────────────
    incomplete   = get_incomplete_days(7)
    unpaid_debts = get_debts(is_paid=0)

    if incomplete:
        st.warning(
            f"⚠️ يوجد **{len(incomplete)}** يوم خلال آخر أسبوع بدون تسجيل مبيعات — "
            f"آخرها: {incomplete[0]}"
        )

    if unpaid_debts:
        on_store  = [d for d in unpaid_debts if d["debt_type"] == "on_store"]
        for_store = [d for d in unpaid_debts if d["debt_type"] == "for_store"]
        if on_store:
            total = sum(d["amount"] - d["paid_amount"] for d in on_store)
            st.error(f"🔴 ديون على المحل (مستحقة للموردين): **{fmt(total)}**")
        if for_store:
            total = sum(d["amount"] - d["paid_amount"] for d in for_store)
            st.info(f"🔵 ديون للمحل (زبائن بالدين): **{fmt(total)}**")

    # ── Monthly quick summary ──────────────────────────────────────────────
    st.subheader("📅 ملخص الشهر الحالي")
    ms = get_summary(month_start, today)
    m_sales     = ms.get("SALE", 0)
    m_purchases = ms.get("PURCHASE", 0)
    m_expenses  = ms.get("EXPENSE", 0)
    m_salaries  = ms.get("SALARY", 0)
    m_advances  = ms.get("ADVANCE", 0)
    m_withdraw  = ms.get("WITHDRAWAL", 0)
    m_out       = m_purchases + m_expenses + m_salaries + m_advances + m_withdraw
    m_net       = m_sales - m_out

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("💰 مبيعات",    fmt(m_sales))
    col2.metric("🛒 مشتريات",   fmt(m_purchases))
    col3.metric("💸 مصروفات",   fmt(m_expenses))
    col4.metric("👥 رواتب+سلف", fmt(m_salaries + m_advances))
    col5.metric("🏧 سحب مالك",  fmt(m_withdraw))
    col6.metric("📈 صافي الشهر",fmt(m_net),
                delta="ربح ✅" if m_net > 0 else "خسارة ⚠️")

    st.divider()

    # ── Recent transactions ────────────────────────────────────────────────
    st.subheader("🕐 آخر العمليات المسجلة")
    recent = get_transactions(limit=8)
    if recent:
        for tx in recent:
            t_info = TRANSACTION_TYPES.get(tx["type"], {})
            emoji  = t_info.get("emoji", "📌")
            label  = t_info.get("label", tx["type"])
            color  = t_info.get("color", "#6366f1")
            emp    = f" — {tx['employee_name']}" if tx.get("employee_name") else ""
            cat    = f" [{tx['category']}]"       if tx.get("category")     else ""
            note   = f" • {tx['notes']}"          if tx.get("notes")        else ""

            st.markdown(f"""
            <div class="tx-row" style="border-right-color:{color};">
                <span style="font-size:1.1em;">{emoji}</span>
                <strong>{label}{emp}{cat}</strong>
                &nbsp;—&nbsp;
                <span style="color:{color};font-weight:700;">{tx['amount']:,.0f} د.ع</span>
                <span style="color:#94a3b8;font-size:.85em;"> | 📅 {tx['date']}{note}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("لا توجد عمليات مسجلة بعد. انتقل لإحدى صفحات الإدخال لتسجيل أول عملية.")

    # ── Sidebar ────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("## 🏪 محل فيروز")
        st.caption("نظام إدارة المحل")
        st.divider()
        st.markdown("### 📋 التنقل السريع")
        st.markdown("""
        - 📊 **لوحة التحكم** — الصفحة الرئيسية
        - 💰 **المبيعات** — تسجيل المبيعات
        - 🛒 **المشتريات** — تسجيل البضاعة
        - 💸 **المصروفات** — المصروفات التشغيلية
        - 👥 **العمال** — الرواتب والسلف
        - 🏧 **السحوبات** — سحب المالك
        - 📋 **الديون** — إدارة الديون
        - 📈 **التقارير** — تقارير مالية
        - ⚙️ **الإعدادات** — إعدادات النظام
        """)
        st.divider()
        if st.button("🚪 تسجيل الخروج", use_container_width=True):
            st.session_state.authenticated = False
            st.rerun()


# ══════════════════════════════ ROUTER ═══════════════════════════════════

if not st.session_state.authenticated:
    show_login()
else:
    show_home()
