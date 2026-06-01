"""
pages/3_🛒_المشتريات.py — تسجيل مشتريات البضاعة
Store purchases recording (no inventory tracking, amounts only)
"""

import streamlit as st
import pandas as pd
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import add_transaction, get_transactions, delete_transaction, get_summary
from common import apply_rtl_style, require_auth, fmt, logout_button

st.set_page_config(page_title="المشتريات — محل فيروز", page_icon="🛒", layout="wide")
apply_rtl_style()
require_auth()

st.title("🛒 تسجيل المشتريات")
st.caption("سجّل مشتريات البضاعة — المبلغ فقط بدون تتبع الكمية")

# ── Purchase categories ────────────────────────────────────────────────────
PURCHASE_CATS = [
    "مشروبات وعصائر", "مياه معدنية", "شيبس وسناكس",
    "بقوليات وحبوب", "حلويات", "سجائر", "مواد تنظيف",
    "معلبات", "ألبان ومشتقات", "مواد غذائية عامة", "أخرى"
]

tab1, tab2 = st.tabs(["➕ تسجيل مشتريات", "📋 سجل المشتريات"])

# ═══════════════════ TAB 1: RECORD ════════════════════════════════════════
with tab1:
    st.subheader("تسجيل عملية شراء جديدة")

    with st.form("purchase_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            p_date    = st.date_input("📅 تاريخ الشراء", value=date.today())
            amount    = st.number_input("💰 المبلغ (د.ع)", min_value=0, step=500,
                                        format="%d")
        with col2:
            category  = st.selectbox("📦 نوع البضاعة", PURCHASE_CATS)
            supplier  = st.text_input("🏭 المورد (اختياري)",
                                      placeholder="اسم المورد أو الشركة")

        notes = st.text_area("📝 ملاحظات",
                             placeholder="مثال: 20 كرتون مياه + شيبس متنوع...",
                             height=80)

        is_credit = st.checkbox("📋 هذا الشراء بالدين (يسجل أيضاً في صفحة الديون)")

        submitted = st.form_submit_button("✅ حفظ", type="primary",
                                          use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("⚠️ أدخل مبلغاً أكبر من صفر")
            else:
                full_notes = notes or ""
                if supplier:
                    full_notes = f"{supplier} — {full_notes}" if full_notes else supplier

                add_transaction(
                    date=p_date.isoformat(),
                    type_="PURCHASE",
                    amount=float(amount),
                    category=category,
                    notes=full_notes or None,
                )

                # Also record as debt if credit purchase
                if is_credit:
                    from db import add_debt
                    add_debt(
                        date=p_date.isoformat(),
                        debt_type="on_store",
                        party_name=supplier or "مورد غير محدد",
                        amount=float(amount),
                        notes=f"شراء بالدين — {category}",
                    )
                    st.success(f"✅ تم تسجيل الشراء ({fmt(amount)}) وإضافته للديون ✅")
                else:
                    st.success(f"✅ تم تسجيل الشراء — {fmt(amount)}")
                st.rerun()

    # ── This month summary ─────────────────────────────────────────────────
    st.markdown("---")
    month_start = date.today().replace(day=1).isoformat()
    today_str   = date.today().isoformat()
    ms          = get_summary(month_start, today_str)
    monthly_p   = ms.get("PURCHASE", 0)

    st.metric("🛒 إجمالي مشتريات هذا الشهر", fmt(monthly_p))


# ═══════════════════ TAB 2: LOG ═══════════════════════════════════════════
with tab2:
    st.subheader("📋 سجل المشتريات")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        from_d = st.date_input("من", value=date.today().replace(day=1), key="p_from")
    with col_f2:
        to_d   = st.date_input("إلى", value=date.today(), key="p_to")
    with col_f3:
        cat_filter = st.selectbox("نوع البضاعة", ["الكل"] + PURCHASE_CATS, key="p_cat")

    purchases = get_transactions(
        type_="PURCHASE",
        start_date=from_d.isoformat(),
        end_date=to_d.isoformat()
    )

    if cat_filter != "الكل":
        purchases = [p for p in purchases if p.get("category") == cat_filter]

    if purchases:
        total = sum(p["amount"] for p in purchases)
        col1, col2 = st.columns(2)
        col1.metric("💰 الإجمالي", fmt(total))
        col2.metric("📊 عدد العمليات", len(purchases))

        # By category breakdown
        cat_totals = {}
        for p in purchases:
            c = p.get("category") or "غير محدد"
            cat_totals[c] = cat_totals.get(c, 0) + p["amount"]

        if len(cat_totals) > 1:
            st.markdown("**📊 توزيع المشتريات حسب النوع:**")
            for cat, tot in sorted(cat_totals.items(), key=lambda x: -x[1]):
                pct = (tot / total * 100) if total > 0 else 0
                st.markdown(
                    f"<div class='sum-row'>"
                    f"<span>📦 {cat}</span>"
                    f"<span style='color:#f59e0b;font-weight:700;'>{fmt(tot)} ({pct:.0f}%)</span>"
                    f"</div>",
                    unsafe_allow_html=True
                )

        st.markdown("---")
        # Detailed table
        df = pd.DataFrame(purchases)[["date", "category", "amount", "notes"]]
        df.columns = ["التاريخ", "النوع", "المبلغ (د.ع)", "ملاحظات"]
        df["المبلغ (د.ع)"] = df["المبلغ (د.ع)"].apply(lambda x: f"{x:,.0f}")
        df["ملاحظات"]      = df["ملاحظات"].fillna("—")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Delete
        st.markdown("---")
        ids    = {f"{p['date']} | {p.get('category','?')} | {fmt(p['amount'])}": p["id"]
                  for p in purchases}
        chosen = st.selectbox("اختر للحذف", list(ids.keys()), key="del_p")
        if st.button("🗑️ حذف", key="del_p_btn"):
            delete_transaction(ids[chosen])
            st.success("تم الحذف")
            st.rerun()
    else:
        st.info("لا توجد مشتريات مسجلة في هذه الفترة.")

logout_button()
