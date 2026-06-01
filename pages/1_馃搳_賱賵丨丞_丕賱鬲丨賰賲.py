"""
pages/1_📊_لوحة_التحكم.py — لوحة التحكم اليومية
Daily dashboard: quick add, metrics, alerts, recent transactions
"""

import streamlit as st
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import (
    get_summary, get_transactions, get_incomplete_days, get_debts,
    add_transaction, get_employees, close_day, get_day
)
from common import (
    apply_rtl_style, require_auth, fmt, colored_amount,
    tx_badge_html, TRANSACTION_TYPES, EXPENSE_CATEGORIES, logout_button
)

st.set_page_config(page_title="لوحة التحكم — محل فيروز", page_icon="📊", layout="wide")
apply_rtl_style()
require_auth()

today        = date.today().isoformat()
today_pretty = date.today().strftime("%A %d/%m/%Y")

# ─────────────────────────── Header ──────────────────────────────────────
col_t, col_d = st.columns([3, 1])
col_t.title("📊 لوحة التحكم")
col_d.markdown(f"<p style='padding-top:14px;color:#64748b;'>📅 {today_pretty}</p>",
               unsafe_allow_html=True)

# ─────────────────────────── Today metrics ───────────────────────────────
summary     = get_summary(today, today)
sales       = summary.get("SALE", 0)
purchases   = summary.get("PURCHASE", 0)
expenses    = summary.get("EXPENSE", 0)
salaries    = summary.get("SALARY", 0)
advances    = summary.get("ADVANCE", 0)
withdrawals = summary.get("WITHDRAWAL", 0)
total_out   = purchases + expenses + salaries + advances + withdrawals
net         = sales - total_out

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("💰 المبيعات",        fmt(sales))
c2.metric("🛒 المشتريات",       fmt(purchases))
c3.metric("💸 المصروفات",       fmt(expenses))
c4.metric("👥 رواتب + سلف",    fmt(salaries + advances))
c5.metric("📈 صافي اليوم",      fmt(net),
          delta="ربح ✅" if net > 0 else ("±0" if net == 0 else "خسارة ⚠️"))

st.divider()

# ─────────────────────────── Quick Add ───────────────────────────────────
st.subheader("⚡ إضافة عملية سريعة")

with st.form("quick_add_form", clear_on_submit=True):
    col_type, col_amount, col_date = st.columns([2, 2, 1])

    with col_type:
        type_options = [
            ("💰 مبيعات اليوم",    "SALE"),
            ("🛒 مشتريات بضاعة",   "PURCHASE"),
            ("💸 مصروف تشغيلي",    "EXPENSE"),
            ("👤 راتب عامل",       "SALARY"),
            ("💳 سلفة عامل",       "ADVANCE"),
            ("🏧 سحب شخصي",        "WITHDRAWAL"),
        ]
        chosen = st.selectbox("نوع العملية", type_options,
                              format_func=lambda x: x[0])
        type_code = chosen[1]

    with col_amount:
        amount = st.number_input("المبلغ (د.ع)", min_value=0, step=500,
                                 format="%d")

    with col_date:
        entry_date = st.date_input("التاريخ", value=date.today())

    # Contextual fields
    col_ctx1, col_ctx2 = st.columns(2)
    with col_ctx1:
        emp_id  = None
        category = None
        if type_code in ("SALARY", "ADVANCE"):
            emps = get_employees()
            if emps:
                emp = st.selectbox("العامل", emps, format_func=lambda e: e["name"])
                emp_id = emp["id"]
            else:
                st.warning("لا يوجد عمال — أضف من صفحة العمال أولاً")
        elif type_code == "EXPENSE":
            category = st.selectbox("فئة المصروف", EXPENSE_CATEGORIES)
        elif type_code == "SALE":
            shift = st.selectbox("المناوبة (اختياري)", ["—", "صباح", "مساء", "ليل"])
            shift = None if shift == "—" else shift
        else:
            st.empty()

    with col_ctx2:
        notes = st.text_input("ملاحظة (اختياري)", placeholder="مثال: تصليح ثلاجة")

    submitted = st.form_submit_button("✅ حفظ العملية", type="primary",
                                      use_container_width=True)
    if submitted:
        if amount <= 0:
            st.error("⚠️ أدخل مبلغاً أكبر من صفر")
        else:
            add_transaction(
                date=entry_date.isoformat(),
                type_=type_code,
                amount=float(amount),
                category=category,
                employee_id=emp_id,
                notes=notes or None,
                shift=locals().get("shift"),
            )
            st.success(f"✅ تم الحفظ بنجاح — {fmt(amount)}")
            st.rerun()

st.divider()

# ─────────────────────────── Main columns ─────────────────────────────────
col_left, col_right = st.columns([3, 1])

# ── Recent transactions ──────────────────────────────────────────────────
with col_left:
    st.subheader("🕐 آخر العمليات")
    recent = get_transactions(limit=15)
    if recent:
        for tx in recent:
            t_info = TRANSACTION_TYPES.get(tx["type"], {})
            color  = t_info.get("color", "#6366f1")
            emoji  = t_info.get("emoji", "📌")
            label  = t_info.get("label", tx["type"])
            emp    = f" — {tx['employee_name']}" if tx.get("employee_name") else ""
            cat    = f" [{tx['category']}]"       if tx.get("category")     else ""
            note   = f" • {tx['notes']}"          if tx.get("notes")        else ""

            c_tx, c_del = st.columns([10, 1])
            with c_tx:
                st.markdown(f"""
                <div class="tx-row" style="border-right-color:{color};">
                    {emoji} <strong>{label}{emp}{cat}</strong>
                    &nbsp;—&nbsp;
                    <span style="color:{color};font-weight:700;">{tx['amount']:,.0f} د.ع</span>
                    <span style="color:#94a3b8;font-size:.84em;"> | {tx['date']}{note}</span>
                </div>
                """, unsafe_allow_html=True)
            with c_del:
                if st.button("🗑", key=f"del_{tx['id']}", help="حذف"):
                    from db import delete_transaction
                    delete_transaction(tx["id"])
                    st.rerun()
    else:
        st.info("لا توجد عمليات مسجلة بعد.")

# ── Sidebar panel ──────────────────────────────────────────────────────────
with col_right:
    # ── Alerts ────────────────────────────────────────────────────────────
    st.subheader("🔔 التنبيهات")
    incomplete = get_incomplete_days(7)
    if incomplete:
        st.warning(f"⚠️ {len(incomplete)} أيام بدون مبيعات")
        for d in incomplete[:3]:
            st.caption(f"📅 {d}")
    else:
        st.success("✅ مبيعات كل الأيام مسجلة")

    unpaid_on    = get_debts(debt_type="on_store",  is_paid=0)
    unpaid_for   = get_debts(debt_type="for_store", is_paid=0)
    if unpaid_on:
        tot = sum(d["amount"] - d["paid_amount"] for d in unpaid_on)
        st.error(f"🔴 ديون على المحل\n{fmt(tot)}")
    if unpaid_for:
        tot = sum(d["amount"] - d["paid_amount"] for d in unpaid_for)
        st.info(f"🔵 ديون للمحل\n{fmt(tot)}")

    st.divider()

    # ── Close day ─────────────────────────────────────────────────────────
    st.subheader("🔒 إغلاق اليوم")
    day_record = get_day(today)

    if day_record and day_record.get("status") == "closed":
        closed_actual = day_record.get("actual_cash", 0)
        closed_exp    = day_record.get("expected_cash", 0)
        diff          = day_record.get("difference", 0)
        st.success("✅ اليوم مغلق")
        st.caption(f"الفعلي: {fmt(closed_actual)}")
        st.caption(f"المتوقع: {fmt(closed_exp)}")
        if diff != 0:
            sign = "زيادة" if diff > 0 else "نقص"
            st.caption(f"الفرق: {sign} {fmt(abs(diff))}")
    else:
        with st.form("close_day_form"):
            st.caption(f"الرصيد المتوقع: **{fmt(sales - total_out + summary.get('_prev',0))}**")
            actual = st.number_input("الرصيد الفعلي في الخزنة (د.ع)",
                                     min_value=0, step=500, format="%d")
            day_notes = st.text_input("ملاحظة اليوم")
            if st.form_submit_button("🔒 إغلاق اليوم", use_container_width=True):
                close_day(today, float(actual), float(net), day_notes or None)
                st.success("✅ تم إغلاق اليوم")
                st.rerun()

logout_button()
