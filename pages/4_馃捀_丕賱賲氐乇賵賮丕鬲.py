"""
pages/4_💸_المصروفات.py — المصروفات التشغيلية
Operational expenses recording
"""

import streamlit as st
import pandas as pd
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import add_transaction, get_transactions, delete_transaction, get_summary
from common import (apply_rtl_style, require_auth, fmt, logout_button,
                    EXPENSE_CATEGORIES)

st.set_page_config(page_title="المصروفات — محل فيروز", page_icon="💸", layout="wide")
apply_rtl_style()
require_auth()

st.title("💸 المصروفات التشغيلية")
st.caption("كهرباء، صيانة، نقل، أدوات، وكل مصروف للمحل")

tab1, tab2 = st.tabs(["➕ تسجيل مصروف", "📋 سجل المصروفات"])

# ═══════════════════ TAB 1: RECORD ════════════════════════════════════════
with tab1:
    st.subheader("تسجيل مصروف جديد")

    with st.form("expense_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            e_date   = st.date_input("📅 التاريخ", value=date.today())
            amount   = st.number_input("💰 المبلغ (د.ع)", min_value=0,
                                        step=500, format="%d")
        with col2:
            category = st.selectbox("📂 التصنيف", EXPENSE_CATEGORIES)
            # Suggested descriptions per category
            suggestions = {
                "كهرباء":             "فاتورة كهرباء",
                "صيانة":              "صيانة وتصليح",
                "نقل":                "أجور نقل",
                "أدوات ومستلزمات":    "شراء أدوات",
                "إيجار":              "إيجار شهري",
                "مواد تنظيف":         "مواد تنظيف",
                "إعلانات":            "إعلان وتسويق",
            }
            placeholder = suggestions.get(category, "وصف المصروف")

        notes = st.text_area("📝 تفاصيل المصروف",
                             placeholder=placeholder,
                             height=80)

        submitted = st.form_submit_button("✅ حفظ المصروف", type="primary",
                                          use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("⚠️ أدخل مبلغاً أكبر من صفر")
            else:
                add_transaction(
                    date=e_date.isoformat(),
                    type_="EXPENSE",
                    amount=float(amount),
                    category=category,
                    notes=notes or None,
                )
                st.success(f"✅ تم تسجيل مصروف {category} — {fmt(amount)}")
                st.rerun()

    # ── Quick expense buttons ──────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### ⚡ مصاريف متكررة شائعة")
    st.caption("اضغط لفتح نموذج الإضافة مع القيم المعبأة مسبقاً")

    quick_cats = [
        ("⚡ كهرباء",        "كهرباء",           "فاتورة كهرباء"),
        ("🔧 صيانة",          "صيانة",             "صيانة وتصليح"),
        ("🚛 نقل",            "نقل",               "أجور نقل"),
        ("🧹 تنظيف",          "مواد تنظيف",        "مواد تنظيف"),
    ]
    cols = st.columns(4)
    for i, (lbl, cat, desc) in enumerate(quick_cats):
        if cols[i].button(lbl, use_container_width=True):
            st.session_state["quick_expense_cat"]  = cat
            st.session_state["quick_expense_desc"] = desc

    if "quick_expense_cat" in st.session_state:
        st.info(f"📌 التصنيف المحدد: **{st.session_state.quick_expense_cat}** — "
                f"أدخل المبلغ في النموذج أعلاه")


# ═══════════════════ TAB 2: LOG ═══════════════════════════════════════════
with tab2:
    st.subheader("📋 سجل المصروفات")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        from_d = st.date_input("من", value=date.today().replace(day=1), key="e_from")
    with col_f2:
        to_d   = st.date_input("إلى", value=date.today(), key="e_to")
    with col_f3:
        cat_f  = st.selectbox("التصنيف", ["الكل"] + EXPENSE_CATEGORIES, key="e_cat")

    expenses = get_transactions(
        type_="EXPENSE",
        start_date=from_d.isoformat(),
        end_date=to_d.isoformat()
    )
    if cat_f != "الكل":
        expenses = [e for e in expenses if e.get("category") == cat_f]

    if expenses:
        total = sum(e["amount"] for e in expenses)

        # Summary by category
        cat_totals = {}
        for e in expenses:
            c = e.get("category") or "غير محدد"
            cat_totals[c] = cat_totals.get(c, 0) + e["amount"]

        col1, col2 = st.columns(2)
        col1.metric("💸 إجمالي المصروفات", fmt(total))
        col2.metric("📊 عدد العمليات", len(expenses))

        # Category breakdown
        st.markdown("**📊 المصروفات حسب التصنيف:**")
        for cat, tot in sorted(cat_totals.items(), key=lambda x: -x[1]):
            pct = (tot / total * 100) if total > 0 else 0
            bar_w = int(pct)
            st.markdown(
                f"<div class='sum-row'>"
                f"<span>💸 {cat}</span>"
                f"<span style='color:#ef4444;font-weight:700;'>{fmt(tot)} ({pct:.0f}%)</span>"
                f"</div>",
                unsafe_allow_html=True
            )

        st.markdown("---")
        df = pd.DataFrame(expenses)[["date", "category", "amount", "notes"]]
        df.columns = ["التاريخ", "التصنيف", "المبلغ (د.ع)", "التفاصيل"]
        df["المبلغ (د.ع)"] = df["المبلغ (د.ع)"].apply(lambda x: f"{x:,.0f}")
        df["التفاصيل"]     = df["التفاصيل"].fillna("—")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Delete
        st.markdown("---")
        ids    = {f"{e['date']} | {e.get('category','?')} | {fmt(e['amount'])}": e["id"]
                  for e in expenses}
        chosen = st.selectbox("اختر للحذف", list(ids.keys()), key="del_e_sel")
        if st.button("🗑️ حذف", key="del_e_btn"):
            delete_transaction(ids[chosen])
            st.success("تم الحذف")
            st.rerun()

        # Export
        st.markdown("---")
        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("📥 تصدير Excel/CSV", csv,
                           file_name=f"مصروفات_{from_d}_{to_d}.csv",
                           mime="text/csv")
    else:
        st.info("لا توجد مصروفات مسجلة في هذه الفترة.")

logout_button()
