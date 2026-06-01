"""
pages/6_🏧_السحوبات.py — سحوبات صاحب المحل
Owner personal withdrawals
"""

import streamlit as st
import pandas as pd
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import add_transaction, get_transactions, delete_transaction, get_summary, get_setting
from common import apply_rtl_style, require_auth, fmt, logout_button

st.set_page_config(page_title="السحوبات — محل فيروز", page_icon="🏧", layout="wide")
apply_rtl_style()
require_auth()

owner = get_setting("owner_name", "تحسين")
st.title(f"🏧 سحوبات {owner}")
st.caption("كل مبلغ تسحبه من المحل للاستخدام الشخصي يُسجَّل هنا")

tab1, tab2 = st.tabs(["➕ تسجيل سحب", "📋 سجل السحوبات"])

# ═══════════════════ TAB 1: RECORD ════════════════════════════════════════
with tab1:
    st.subheader(f"تسجيل سحب شخصي جديد")

    # ── This month / year stats ─────────────────────────────────────────────
    today_str   = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()
    year_start  = date.today().replace(month=1, day=1).isoformat()

    ms = get_summary(month_start, today_str)
    ys = get_summary(year_start, today_str)

    c1, c2, c3 = st.columns(3)
    c1.metric("🏧 سحوبات هذا الشهر",  fmt(ms.get("WITHDRAWAL", 0)))
    c2.metric("🏧 سحوبات هذا العام",   fmt(ys.get("WITHDRAWAL", 0)))
    c3.metric("💰 مبيعات هذا الشهر",  fmt(ms.get("SALE", 0)))

    st.markdown("---")

    WITHDRAWAL_REASONS = [
        "مصروف شخصي",
        "مصروف عائلي",
        "فواتير منزلية",
        "علاج ودواء",
        "تعليم",
        "سفر",
        "مناسبة اجتماعية",
        "أخرى",
    ]

    with st.form("withdrawal_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            w_date  = st.date_input("📅 التاريخ", value=date.today())
            amount  = st.number_input("💰 المبلغ (د.ع)", min_value=0,
                                       step=5000, format="%d")
        with col2:
            reason  = st.selectbox("📂 السبب", WITHDRAWAL_REASONS)
            notes   = st.text_input("ملاحظة إضافية",
                                    placeholder="مثال: دواء + مصروف أسبوعي")

        submitted = st.form_submit_button("✅ تسجيل السحب", type="primary",
                                           use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("⚠️ أدخل مبلغاً أكبر من صفر")
            else:
                full_note = reason
                if notes:
                    full_note = f"{reason} — {notes}"
                add_transaction(
                    date=w_date.isoformat(),
                    type_="WITHDRAWAL",
                    amount=float(amount),
                    category=reason,
                    notes=full_note,
                )
                st.success(f"✅ تم تسجيل السحب — {fmt(amount)}")
                st.rerun()

    # ── Quick amounts ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### ⚡ مبالغ شائعة")
    st.caption("اضغط لملء المبلغ في النموذج أعلاه (أو أدخل مبلغاً مخصصاً)")
    quick_amounts = [10_000, 25_000, 50_000, 100_000, 250_000]
    cols = st.columns(len(quick_amounts))
    for i, qa in enumerate(quick_amounts):
        cols[i].markdown(
            f"<div style='text-align:center;background:#f1f5f9;border-radius:8px;"
            f"padding:8px;font-weight:600;color:#6366f1;'>{qa:,}</div>",
            unsafe_allow_html=True
        )


# ═══════════════════ TAB 2: LOG ═══════════════════════════════════════════
with tab2:
    st.subheader("📋 سجل السحوبات")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        from_d = st.date_input("من", value=date.today().replace(day=1), key="w_from")
    with col_f2:
        to_d   = st.date_input("إلى", value=date.today(), key="w_to")

    withdrawals = get_transactions(
        type_="WITHDRAWAL",
        start_date=from_d.isoformat(),
        end_date=to_d.isoformat()
    )

    if withdrawals:
        total = sum(w["amount"] for w in withdrawals)
        col1, col2 = st.columns(2)
        col1.metric("🏧 إجمالي السحوبات", fmt(total))
        col2.metric("📊 عدد العمليات", len(withdrawals))

        # By reason
        reason_totals = {}
        for w in withdrawals:
            r = w.get("category") or "أخرى"
            reason_totals[r] = reason_totals.get(r, 0) + w["amount"]

        if len(reason_totals) > 1:
            st.markdown("**📊 توزيع السحوبات:**")
            for reason, tot in sorted(reason_totals.items(), key=lambda x: -x[1]):
                pct = (tot / total * 100) if total > 0 else 0
                st.markdown(
                    f"<div class='sum-row'>"
                    f"<span>🏧 {reason}</span>"
                    f"<span style='color:#dc2626;font-weight:700;'>{fmt(tot)} ({pct:.0f}%)</span>"
                    f"</div>",
                    unsafe_allow_html=True
                )

        st.markdown("---")
        df = pd.DataFrame(withdrawals)[["date", "category", "amount", "notes"]]
        df.columns = ["التاريخ", "السبب", "المبلغ (د.ع)", "ملاحظات"]
        df["المبلغ (د.ع)"] = df["المبلغ (د.ع)"].apply(lambda x: f"{x:,.0f}")
        df["ملاحظات"]      = df["ملاحظات"].fillna("—")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Delete
        st.markdown("---")
        ids    = {f"{w['date']} | {w.get('category','?')} | {fmt(w['amount'])}": w["id"]
                  for w in withdrawals}
        chosen = st.selectbox("اختر للحذف", list(ids.keys()))
        if st.button("🗑️ حذف", key="del_w_btn"):
            delete_transaction(ids[chosen])
            st.success("تم الحذف")
            st.rerun()

        # Export
        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("📥 تصدير CSV", csv,
                           file_name=f"سحوبات_{from_d}_{to_d}.csv",
                           mime="text/csv")
    else:
        st.info("لا توجد سحوبات مسجلة في هذه الفترة.")

logout_button()
