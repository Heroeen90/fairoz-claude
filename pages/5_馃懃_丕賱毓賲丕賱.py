"""
pages/5_👥_العمال.py — إدارة العمال والرواتب والسلف
Employee management: add/edit workers, record salaries and advances
"""

import streamlit as st
import pandas as pd
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import (
    get_employees, add_employee, update_employee, deactivate_employee,
    add_transaction, get_transactions, delete_transaction,
    get_employee_summary, get_summary
)
from common import apply_rtl_style, require_auth, fmt, logout_button

st.set_page_config(page_title="العمال — محل فيروز", page_icon="👥", layout="wide")
apply_rtl_style()
require_auth()

st.title("👥 إدارة العمال")
st.caption("رواتب وسلف العمال — بدون راتب ثابت، كل عملية تُسجَّل منفردة")

tab1, tab2, tab3 = st.tabs(["💳 تسجيل راتب / سلفة", "👤 العمال وسجلاتهم", "➕ إدارة قائمة العمال"])


# ═══════════════════ TAB 1: SALARY / ADVANCE ══════════════════════════════
with tab1:
    st.subheader("تسجيل راتب أو سلفة")
    employees = get_employees(active_only=True)

    if not employees:
        st.warning("⚠️ لا يوجد عمال مسجلون. أضف عاملاً من تبويب 'إدارة قائمة العمال' أولاً.")
    else:
        with st.form("pay_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                emp     = st.selectbox("👤 العامل", employees,
                                       format_func=lambda e: e["name"])
                pay_type = st.radio("نوع العملية",
                                    ["👤 راتب", "💳 سلفة"],
                                    horizontal=True)
            with col2:
                pay_date = st.date_input("📅 التاريخ", value=date.today())
                amount   = st.number_input("💰 المبلغ (د.ع)", min_value=0,
                                            step=5000, format="%d")

            notes = st.text_area("📝 ملاحظة",
                                  placeholder="مثال: راتب شهر يناير — دفعة أولى",
                                  height=70)

            submitted = st.form_submit_button("✅ حفظ", type="primary",
                                              use_container_width=True)
            if submitted:
                if amount <= 0:
                    st.error("⚠️ أدخل مبلغاً أكبر من صفر")
                else:
                    type_code = "SALARY" if "راتب" in pay_type else "ADVANCE"
                    type_label = "الراتب" if type_code == "SALARY" else "السلفة"
                    add_transaction(
                        date=pay_date.isoformat(),
                        type_=type_code,
                        amount=float(amount),
                        employee_id=emp["id"],
                        notes=notes or None,
                    )
                    st.success(f"✅ تم تسجيل {type_label} للعامل {emp['name']} — {fmt(amount)}")
                    st.rerun()

        # ── Quick summary current month ─────────────────────────────────────
        st.markdown("---")
        st.markdown("#### 📊 ملخص رواتب وسلف الشهر الحالي")
        month_start = date.today().replace(day=1).isoformat()
        today_str   = date.today().isoformat()

        rows = []
        for emp in employees:
            s = get_employee_summary(emp["id"], month_start, today_str)
            sal = s.get("SALARY", 0)
            adv = s.get("ADVANCE", 0)
            if sal > 0 or adv > 0:
                rows.append({
                    "العامل": emp["name"],
                    "رواتب (د.ع)":  f"{sal:,.0f}",
                    "سلف (د.ع)":    f"{adv:,.0f}",
                    "الإجمالي (د.ع)": f"{sal+adv:,.0f}",
                })
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("لم تُسجَّل رواتب أو سلف هذا الشهر بعد.")


# ═══════════════════ TAB 2: EMPLOYEE RECORDS ══════════════════════════════
with tab2:
    st.subheader("سجلات كل عامل")
    employees = get_employees(active_only=True)

    if not employees:
        st.info("لا يوجد عمال مسجلون.")
    else:
        selected_emp = st.selectbox("اختر عاملاً", employees,
                                    format_func=lambda e: e["name"],
                                    key="emp_sel")

        col_f1, col_f2 = st.columns(2)
        with col_f1:
            from_d = st.date_input("من", value=date.today().replace(day=1), key="emp_from")
        with col_f2:
            to_d   = st.date_input("إلى", value=date.today(), key="emp_to")

        # ── Summary ─────────────────────────────────────────────────────────
        summary = get_employee_summary(
            selected_emp["id"],
            from_d.isoformat(),
            to_d.isoformat()
        )
        salaries_total = summary.get("SALARY", 0)
        advances_total = summary.get("ADVANCE", 0)
        grand_total    = salaries_total + advances_total

        c1, c2, c3 = st.columns(3)
        c1.metric("👤 رواتب",       fmt(salaries_total))
        c2.metric("💳 سلف",         fmt(advances_total))
        c3.metric("💰 الإجمالي",    fmt(grand_total))

        # ── Transactions ────────────────────────────────────────────────────
        txs = get_transactions(
            type_=["SALARY", "ADVANCE"],
            employee_id=selected_emp["id"],
            start_date=from_d.isoformat(),
            end_date=to_d.isoformat()
        )

        if txs:
            for tx in txs:
                is_salary = tx["type"] == "SALARY"
                color  = "#6366f1" if is_salary else "#8b5cf6"
                emoji  = "👤" if is_salary else "💳"
                label  = "راتب" if is_salary else "سلفة"
                note   = f" — {tx['notes']}" if tx.get("notes") else ""

                c_tx, c_del = st.columns([10, 1])
                with c_tx:
                    st.markdown(
                        f'<div class="tx-row" style="border-right-color:{color};">'
                        f'{emoji} <strong>{label}</strong>'
                        f' — <span style="color:{color};font-weight:700;">{tx["amount"]:,.0f} د.ع</span>'
                        f' <span style="color:#94a3b8;font-size:.85em;">| {tx["date"]}{note}</span>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                with c_del:
                    if st.button("🗑", key=f"del_emp_tx_{tx['id']}"):
                        delete_transaction(tx["id"])
                        st.rerun()
        else:
            st.info("لا توجد سجلات في هذه الفترة.")


# ═══════════════════ TAB 3: MANAGE EMPLOYEES ══════════════════════════════
with tab3:
    col_add, col_list = st.columns([1, 2])

    with col_add:
        st.subheader("➕ إضافة عامل جديد")
        with st.form("add_emp_form", clear_on_submit=True):
            name  = st.text_input("اسم العامل *", placeholder="مثال: علي حسن")
            phone = st.text_input("رقم الهاتف (اختياري)")
            notes = st.text_input("ملاحظة (اختياري)")
            if st.form_submit_button("➕ إضافة", type="primary",
                                     use_container_width=True):
                if not name.strip():
                    st.error("أدخل اسم العامل")
                else:
                    ok, msg = add_employee(name.strip(), phone or None, notes or None)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with col_list:
        st.subheader("📋 قائمة العمال")
        all_emps = get_employees(active_only=False)

        if not all_emps:
            st.info("لا يوجد عمال مسجلون بعد.")
        else:
            for emp in all_emps:
                status = "🟢 نشط" if emp["is_active"] else "🔴 غير نشط"
                with st.expander(f"{emp['name']} — {status}"):
                    with st.form(f"edit_emp_{emp['id']}"):
                        e_name   = st.text_input("الاسم", value=emp["name"])
                        e_phone  = st.text_input("الهاتف", value=emp.get("phone") or "")
                        e_notes  = st.text_input("ملاحظة", value=emp.get("notes") or "")
                        e_active = st.checkbox("نشط", value=bool(emp["is_active"]))

                        c1, c2 = st.columns(2)
                        if c1.form_submit_button("💾 حفظ التعديلات", use_container_width=True):
                            update_employee(emp["id"], e_name, e_phone or None,
                                            e_notes or None, int(e_active))
                            st.success("✅ تم الحفظ")
                            st.rerun()

                        if c2.form_submit_button("🔴 تعطيل", use_container_width=True):
                            deactivate_employee(emp["id"])
                            st.warning("تم تعطيل العامل")
                            st.rerun()

                    # ── All-time totals ──────────────────────────────────────
                    s = get_employee_summary(emp["id"])
                    sal = s.get("SALARY", 0)
                    adv = s.get("ADVANCE", 0)
                    st.caption(
                        f"إجمالي الرواتب: **{fmt(sal)}** | "
                        f"إجمالي السلف: **{fmt(adv)}** | "
                        f"المجموع: **{fmt(sal+adv)}**"
                    )

logout_button()
