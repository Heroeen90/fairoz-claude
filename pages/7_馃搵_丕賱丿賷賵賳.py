"""
pages/7_📋_الديون.py — إدارة الديون
Two-way debt tracking: debts ON the store (suppliers) and debts FOR the store (customers)
"""

import streamlit as st
import pandas as pd
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import add_debt, get_debts, pay_debt, delete_debt
from common import apply_rtl_style, require_auth, fmt, logout_button

st.set_page_config(page_title="الديون — محل فيروز", page_icon="📋", layout="wide")
apply_rtl_style()
require_auth()

st.title("📋 إدارة الديون")

# ── Summary ────────────────────────────────────────────────────────────────
all_on    = get_debts(debt_type="on_store",  is_paid=0)
all_for   = get_debts(debt_type="for_store", is_paid=0)
total_on  = sum(d["amount"] - d["paid_amount"] for d in all_on)
total_for = sum(d["amount"] - d["paid_amount"] for d in all_for)
net_debt  = total_for - total_on

c1, c2, c3 = st.columns(3)
c1.metric("🔴 ديون على المحل (للموردين)", fmt(total_on),
          delta="يجب الدفع" if total_on > 0 else None,
          delta_color="inverse")
c2.metric("🔵 ديون للمحل (من الزبائن)", fmt(total_for),
          delta="مستحق لنا" if total_for > 0 else None)
c3.metric("📊 الصافي",
          fmt(abs(net_debt)),
          delta="لصالحنا ✅" if net_debt >= 0 else "علينا ⚠️",
          delta_color="normal" if net_debt >= 0 else "inverse")

st.divider()

tab1, tab2, tab3 = st.tabs([
    "➕ تسجيل دين جديد",
    "🔴 ديون على المحل",
    "🔵 ديون للمحل"
])


# ═══════════════════ TAB 1: ADD DEBT ══════════════════════════════════════
with tab1:
    st.subheader("تسجيل دين جديد")

    with st.form("debt_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            debt_type = st.radio(
                "نوع الدين",
                ["🔴 دين على المحل (من مورد)", "🔵 دين للمحل (زبون بالدين)"],
                help="دين على المحل = اشترينا بالدين | دين للمحل = زبون أخذ بالدين"
            )
            d_date    = st.date_input("📅 التاريخ", value=date.today())

        with col2:
            party = st.text_input(
                "🏭 الطرف الآخر *",
                placeholder="اسم المورد أو الزبون"
            )
            amount = st.number_input("💰 المبلغ (د.ع)", min_value=0,
                                      step=1000, format="%d")

        notes = st.text_area("📝 ملاحظات",
                              placeholder="مثال: 3 كرتون مياه + شيبس...",
                              height=70)

        submitted = st.form_submit_button("✅ تسجيل الدين", type="primary",
                                           use_container_width=True)
        if submitted:
            if not party.strip():
                st.error("⚠️ أدخل اسم الطرف الآخر (المورد أو الزبون)")
            elif amount <= 0:
                st.error("⚠️ أدخل مبلغاً أكبر من صفر")
            else:
                d_type = "on_store" if "على المحل" in debt_type else "for_store"
                add_debt(
                    date=d_date.isoformat(),
                    debt_type=d_type,
                    party_name=party.strip(),
                    amount=float(amount),
                    notes=notes or None,
                )
                label = "على المحل" if d_type == "on_store" else "للمحل"
                st.success(f"✅ تم تسجيل الدين ({label}) — {party} — {fmt(amount)}")
                st.rerun()


# ═══════════════════ TAB 2: DEBTS ON STORE ════════════════════════════════
with tab2:
    st.subheader("🔴 الديون على المحل (مستحقة للموردين)")

    show_paid = st.checkbox("إظهار المسددة أيضاً", key="on_paid")
    debts     = get_debts(debt_type="on_store", is_paid=0 if not show_paid else None)

    if not debts:
        st.success("✅ لا توجد ديون غير مسددة على المحل 🎉")
    else:
        for debt in debts:
            remaining = debt["amount"] - debt["paid_amount"]
            is_fully_paid = debt["is_paid"]
            color = "#6b7280" if is_fully_paid else "#ef4444"
            status = "✅ مسدد" if is_fully_paid else f"متبقي: {fmt(remaining)}"

            with st.expander(
                f"🔴 {debt['party_name']} — {fmt(debt['amount'])} — {status}",
                expanded=not is_fully_paid
            ):
                col_i, col_p = st.columns([2, 1])
                with col_i:
                    st.markdown(f"📅 **التاريخ:** {debt['date']}")
                    st.markdown(f"💰 **المبلغ الكلي:** {fmt(debt['amount'])}")
                    st.markdown(f"✅ **المدفوع:** {fmt(debt['paid_amount'])}")
                    st.markdown(f"🔴 **المتبقي:** {fmt(remaining)}")
                    if debt.get("notes"):
                        st.markdown(f"📝 **ملاحظة:** {debt['notes']}")

                with col_p:
                    if not is_fully_paid:
                        with st.form(f"pay_on_{debt['id']}"):
                            pay_amount = st.number_input(
                                "المبلغ المدفوع",
                                min_value=0.0,
                                max_value=float(remaining),
                                value=float(remaining),
                                step=1000.0,
                                format="%g",
                                key=f"pay_on_input_{debt['id']}"
                            )
                            if st.form_submit_button("💳 تسجيل دفع", type="primary",
                                                     use_container_width=True):
                                pay_debt(debt["id"], pay_amount)
                                st.success("✅ تم تسجيل الدفع")
                                st.rerun()

                    col_del1, col_del2 = st.columns(2)
                    if col_del2.button("🗑️ حذف", key=f"del_on_{debt['id']}"):
                        delete_debt(debt["id"])
                        st.rerun()


# ═══════════════════ TAB 3: DEBTS FOR STORE ═══════════════════════════════
with tab3:
    st.subheader("🔵 الديون للمحل (زبائن بالدين)")

    show_paid2 = st.checkbox("إظهار المسددة أيضاً", key="for_paid")
    debts2     = get_debts(debt_type="for_store", is_paid=0 if not show_paid2 else None)

    if not debts2:
        st.success("✅ لا توجد ديون غير مسددة للمحل")
    else:
        for debt in debts2:
            remaining  = debt["amount"] - debt["paid_amount"]
            is_paid    = debt["is_paid"]
            status     = "✅ مسدد" if is_paid else f"متبقي: {fmt(remaining)}"

            with st.expander(
                f"🔵 {debt['party_name']} — {fmt(debt['amount'])} — {status}",
                expanded=not is_paid
            ):
                col_i, col_p = st.columns([2, 1])
                with col_i:
                    st.markdown(f"📅 **التاريخ:** {debt['date']}")
                    st.markdown(f"💰 **المبلغ الكلي:** {fmt(debt['amount'])}")
                    st.markdown(f"✅ **المستلم:** {fmt(debt['paid_amount'])}")
                    st.markdown(f"🔵 **المتبقي:** {fmt(remaining)}")
                    if debt.get("notes"):
                        st.markdown(f"📝 **ملاحظة:** {debt['notes']}")

                with col_p:
                    if not is_paid:
                        with st.form(f"pay_for_{debt['id']}"):
                            pay_amount = st.number_input(
                                "المبلغ المستلم",
                                min_value=0.0,
                                max_value=float(remaining),
                                value=float(remaining),
                                step=1000.0,
                                format="%g",
                                key=f"pay_for_input_{debt['id']}"
                            )
                            if st.form_submit_button("💳 تسجيل استلام", type="primary",
                                                     use_container_width=True):
                                pay_debt(debt["id"], pay_amount)
                                st.success("✅ تم التسجيل")
                                st.rerun()

                    col_del1, col_del2 = st.columns(2)
                    if col_del2.button("🗑️ حذف", key=f"del_for_{debt['id']}"):
                        delete_debt(debt["id"])
                        st.rerun()

logout_button()
