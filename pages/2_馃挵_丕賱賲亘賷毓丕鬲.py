"""
pages/2_💰_المبيعات.py — تسجيل المبيعات اليومية
Daily sales recording
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import add_transaction, get_transactions, delete_transaction, get_incomplete_days
from common import apply_rtl_style, require_auth, fmt, logout_button

st.set_page_config(page_title="المبيعات — محل فيروز", page_icon="💰", layout="wide")
apply_rtl_style()
require_auth()

st.title("💰 تسجيل المبيعات")
st.caption("سجّل مبيعات كل يوم بسرعة — رقم واحد فقط")

tab1, tab2, tab3 = st.tabs(["➕ تسجيل مبيعات", "📋 سجل المبيعات", "⚠️ أيام ناقصة"])

# ═══════════════════ TAB 1: RECORD SALES ══════════════════════════════════
with tab1:
    st.subheader("تسجيل مبيعات يوم")

    with st.form("sales_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            sale_date = st.date_input("📅 تاريخ المبيعات", value=date.today())
        with col2:
            shift = st.selectbox("المناوبة (اختياري)",
                                 ["يوم كامل", "صباح", "مساء", "ليل"])

        amount = st.number_input(
            "💰 إجمالي المبيعات (د.ع)",
            min_value=0, step=1000, format="%d",
            help="أدخل إجمالي مبيعات اليوم كرقم واحد"
        )

        notes = st.text_input("ملاحظة اختيارية",
                              placeholder="مثال: يوم هادئ، عطلة رسمية...")

        submitted = st.form_submit_button("✅ حفظ المبيعات", type="primary",
                                          use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("⚠️ يجب إدخال مبلغ أكبر من صفر")
            else:
                # Check if sales already exist for this date
                existing = get_transactions(date=sale_date.isoformat(), type_="SALE")
                if existing:
                    st.warning(
                        f"⚠️ يوجد مبيعات مسجلة بالفعل لتاريخ {sale_date} "
                        f"({fmt(existing[0]['amount'])}). سيتم إضافة سجل جديد."
                    )
                add_transaction(
                    date=sale_date.isoformat(),
                    type_="SALE",
                    amount=float(amount),
                    notes=notes or None,
                    shift=shift if shift != "يوم كامل" else None,
                )
                st.success(f"✅ تم تسجيل مبيعات {sale_date.strftime('%d/%m/%Y')} — {fmt(amount)}")
                st.balloons()

    # ── Quick buttons: last 7 days ─────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### 🗓️ تسجيل سريع للأيام السابقة")
    st.caption("اضغط على أي يوم لملء التاريخ تلقائياً")
    cols = st.columns(7)
    for i, col in enumerate(cols):
        d = date.today() - timedelta(days=i)
        existing = get_transactions(date=d.isoformat(), type_="SALE")
        icon = "✅" if existing else "⬜"
        label = d.strftime("%d/%m")
        col.markdown(f"<p style='text-align:center;'>{icon}<br><small>{label}</small></p>",
                     unsafe_allow_html=True)


# ═══════════════════ TAB 2: SALES LOG ═════════════════════════════════════
with tab2:
    st.subheader("📋 سجل المبيعات")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        from_date = st.date_input("من", value=date.today().replace(day=1), key="s_from")
    with col_f2:
        to_date = st.date_input("إلى", value=date.today(), key="s_to")

    sales = get_transactions(
        type_="SALE",
        start_date=from_date.isoformat(),
        end_date=to_date.isoformat()
    )

    if sales:
        total_sales = sum(s["amount"] for s in sales)
        st.metric("💰 إجمالي المبيعات في الفترة", fmt(total_sales))
        st.metric("📊 عدد الأيام المسجلة", len(sales))

        # Display as table
        df = pd.DataFrame(sales)[["date", "amount", "shift", "notes"]]
        df.columns = ["التاريخ", "المبلغ (د.ع)", "المناوبة", "ملاحظة"]
        df["المبلغ (د.ع)"] = df["المبلغ (د.ع)"].apply(lambda x: f"{x:,.0f}")
        df["المناوبة"] = df["المناوبة"].fillna("—")
        df["ملاحظة"]   = df["ملاحظة"].fillna("—")

        st.dataframe(df, use_container_width=True, hide_index=True)

        # Delete option
        st.markdown("---")
        st.caption("🗑️ حذف سجل مبيعات")
        ids    = {f"{s['date']} — {fmt(s['amount'])}": s["id"] for s in sales}
        chosen = st.selectbox("اختر السجل للحذف", list(ids.keys()))
        if st.button("🗑️ حذف", type="secondary"):
            delete_transaction(ids[chosen])
            st.success("تم الحذف")
            st.rerun()
    else:
        st.info("لا توجد مبيعات مسجلة في هذه الفترة.")


# ═══════════════════ TAB 3: MISSING DAYS ══════════════════════════════════
with tab3:
    st.subheader("⚠️ أيام بدون مبيعات مسجلة")
    st.caption("هذه الأيام (آخر 14 يوم) لا تحتوي على أي تسجيل مبيعات")

    missing = get_incomplete_days(14)
    if not missing:
        st.success("✅ ممتاز! جميع أيام الأسبوعين الماضيين مسجلة.")
    else:
        for d in missing:
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"📅 **{d}**")
            if c2.button("تسجيل الآن", key=f"quick_{d}"):
                st.session_state[f"fill_date"] = d

        if "fill_date" in st.session_state:
            fill_d = st.session_state.fill_date
            st.markdown(f"### تسجيل مبيعات يوم {fill_d}")
            with st.form("fill_form"):
                fill_amount = st.number_input("المبلغ (د.ع)", min_value=0, step=1000)
                fill_note   = st.text_input("ملاحظة")
                if st.form_submit_button("✅ حفظ", type="primary"):
                    if fill_amount > 0:
                        add_transaction(date=fill_d, type_="SALE",
                                        amount=float(fill_amount),
                                        notes=fill_note or None)
                        del st.session_state["fill_date"]
                        st.success("✅ تم التسجيل")
                        st.rerun()

logout_button()
