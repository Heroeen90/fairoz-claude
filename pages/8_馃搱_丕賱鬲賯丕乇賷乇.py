"""
pages/8_📈_التقارير.py — التقارير المالية
Financial reports: daily, monthly, annual + "Where did the money go?"
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
import calendar
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import (
    get_summary, get_transactions, get_daily_series,
    get_monthly_series, get_debts, get_setting
)
from common import (
    apply_rtl_style, require_auth, fmt, logout_button,
    TRANSACTION_TYPES, MONTH_NAMES
)

st.set_page_config(page_title="التقارير — محل فيروز", page_icon="📈", layout="wide")
apply_rtl_style()
require_auth()

st.title("📈 التقارير المالية")

tab1, tab2, tab3, tab4 = st.tabs([
    "💡 أين ذهبت الأموال؟",
    "📅 تقرير يومي",
    "📆 تقرير شهري",
    "📊 تقرير سنوي",
])


def build_money_table(summary):
    """Build the 'where did the money go' breakdown dict."""
    sales       = summary.get("SALE",       0)
    purchases   = summary.get("PURCHASE",   0)
    expenses    = summary.get("EXPENSE",    0)
    salaries    = summary.get("SALARY",     0)
    advances    = summary.get("ADVANCE",    0)
    withdrawals = summary.get("WITHDRAWAL", 0)
    total_out   = purchases + expenses + salaries + advances + withdrawals
    net         = sales - total_out
    return {
        "sales": sales, "purchases": purchases, "expenses": expenses,
        "salaries": salaries, "advances": advances, "withdrawals": withdrawals,
        "total_out": total_out, "net": net,
    }


def render_money_breakdown(data, title=""):
    if title:
        st.markdown(f"#### {title}")

    sales       = data["sales"]
    purchases   = data["purchases"]
    expenses    = data["expenses"]
    salaries    = data["salaries"]
    advances    = data["advances"]
    withdrawals = data["withdrawals"]
    total_out   = data["total_out"]
    net         = data["net"]

    # Hero numbers
    c1, c2, c3 = st.columns(3)
    c1.metric("💰 إجمالي المبيعات (الدخل)", fmt(sales))
    c2.metric("💸 إجمالي الخروج", fmt(total_out))
    net_color = "normal" if net >= 0 else "inverse"
    c3.metric("📈 صافي الربح",    fmt(net),
              delta="ربح ✅" if net > 0 else ("تعادل" if net == 0 else "خسارة ⚠️"),
              delta_color=net_color)

    st.markdown("---")
    st.markdown("#### 📊 تفصيل أين ذهبت الأموال:")

    rows = [
        ("🛒 مشتريات البضاعة", purchases, "#f59e0b"),
        ("💸 مصروفات تشغيلية", expenses,  "#ef4444"),
        ("👤 رواتب العمال",    salaries,  "#6366f1"),
        ("💳 سلف العمال",      advances,  "#8b5cf6"),
        ("🏧 سحب صاحب المحل", withdrawals,"#dc2626"),
    ]

    for label, amount, color in rows:
        pct = (amount / sales * 100) if sales > 0 else 0
        bar = min(int(pct), 100)
        st.markdown(
            f"""<div style='margin:6px 0;direction:rtl;'>
                <div style='display:flex;justify-content:space-between;margin-bottom:2px;'>
                    <span style='font-weight:600;'>{label}</span>
                    <span style='color:{color};font-weight:700;'>{fmt(amount)} ({pct:.1f}%)</span>
                </div>
                <div style='background:#f1f5f9;border-radius:4px;height:8px;'>
                    <div style='background:{color};width:{bar}%;height:8px;border-radius:4px;'></div>
                </div>
            </div>""",
            unsafe_allow_html=True
        )

    st.markdown("---")
    net_bg    = "#d1fae5" if net >= 0 else "#fee2e2"
    net_color2 = "#065f46" if net >= 0 else "#991b1b"
    net_icon  = "✅" if net >= 0 else "⚠️"
    st.markdown(
        f"""<div style='background:{net_bg};border-radius:12px;padding:16px 20px;
                        text-align:center;direction:rtl;margin-top:10px;'>
            <span style='font-size:1.8em;font-weight:800;color:{net_color2};'>
                {net_icon} صافي الربح الحقيقي: {fmt(net)}
            </span>
        </div>""",
        unsafe_allow_html=True
    )


# ══════════════════ TAB 1: WHERE DID MONEY GO? ════════════════════════════
with tab1:
    st.subheader("💡 أين ذهبت أموال محل فيروز؟")

    period = st.radio("الفترة الزمنية",
                      ["اليوم", "هذا الأسبوع", "هذا الشهر", "هذا العام", "فترة مخصصة"],
                      horizontal=True)

    today = date.today()
    if period == "اليوم":
        s_date, e_date = today, today
    elif period == "هذا الأسبوع":
        s_date = today - timedelta(days=today.weekday())
        e_date = today
    elif period == "هذا الشهر":
        s_date = today.replace(day=1)
        e_date = today
    elif period == "هذا العام":
        s_date = today.replace(month=1, day=1)
        e_date = today
    else:
        col1, col2 = st.columns(2)
        s_date = col1.date_input("من", value=today.replace(day=1))
        e_date = col2.date_input("إلى", value=today)

    summary = get_summary(s_date.isoformat(), e_date.isoformat())
    data    = build_money_table(summary)

    render_money_breakdown(
        data,
        title=f"الفترة: {s_date.strftime('%d/%m/%Y')} ← {e_date.strftime('%d/%m/%Y')}"
    )

    # Debts summary
    st.markdown("---")
    st.markdown("#### 📋 الديون (معلومات إضافية)")
    on_debts  = get_debts(debt_type="on_store",  is_paid=0)
    for_debts = get_debts(debt_type="for_store", is_paid=0)
    total_on  = sum(d["amount"] - d["paid_amount"] for d in on_debts)
    total_for = sum(d["amount"] - d["paid_amount"] for d in for_debts)

    dc1, dc2 = st.columns(2)
    dc1.metric("🔴 ديون على المحل (غير مسددة)", fmt(total_on))
    dc2.metric("🔵 ديون للمحل (غير مستلمة)",    fmt(total_for))

    # Chart
    try:
        import plotly.graph_objects as go
        labels = ["مشتريات", "مصروفات", "رواتب", "سلف", "سحب مالك"]
        values = [
            data["purchases"], data["expenses"],
            data["salaries"], data["advances"], data["withdrawals"]
        ]
        values = [v for v in values if v > 0]
        labels = [l for l, v in zip(labels, [
            data["purchases"], data["expenses"],
            data["salaries"], data["advances"], data["withdrawals"]
        ]) if v > 0]

        if values:
            fig = go.Figure(go.Pie(
                labels=labels,
                values=values,
                hole=0.5,
                textinfo="label+percent",
                marker_colors=["#f59e0b","#ef4444","#6366f1","#8b5cf6","#dc2626"]
            ))
            fig.update_layout(
                title="توزيع المصروفات",
                height=350,
                font=dict(family="Cairo, sans-serif", size=14),
                showlegend=True,
                legend=dict(orientation="h")
            )
            st.plotly_chart(fig, use_container_width=True)
    except ImportError:
        pass


# ══════════════════ TAB 2: DAILY REPORT ═══════════════════════════════════
with tab2:
    st.subheader("📅 تقرير يومي")

    rep_date = st.date_input("اختر اليوم", value=date.today(), key="daily_date")
    d_str    = rep_date.isoformat()
    summary  = get_summary(d_str, d_str)
    data     = build_money_table(summary)

    render_money_breakdown(data, title=f"يوم {rep_date.strftime('%A %d/%m/%Y')}")

    # Detailed transactions
    st.markdown("---")
    st.markdown("#### 📋 تفاصيل عمليات اليوم")
    txs = get_transactions(date=d_str)
    if txs:
        for tx in txs:
            t_info = TRANSACTION_TYPES.get(tx["type"], {})
            color  = t_info.get("color", "#6366f1")
            emoji  = t_info.get("emoji", "📌")
            label  = t_info.get("label", tx["type"])
            emp    = f" — {tx['employee_name']}" if tx.get("employee_name") else ""
            cat    = f" [{tx['category']}]"       if tx.get("category")     else ""
            note   = f" • {tx['notes']}"          if tx.get("notes")        else ""

            st.markdown(
                f'<div class="tx-row" style="border-right-color:{color};">'
                f'{emoji} <strong>{label}{emp}{cat}</strong>'
                f' — <span style="color:{color};font-weight:700;">{tx["amount"]:,.0f} د.ع</span>'
                f'<span style="color:#94a3b8;font-size:.84em;">{note}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
    else:
        st.info("لا توجد عمليات مسجلة في هذا اليوم.")


# ══════════════════ TAB 3: MONTHLY REPORT ═════════════════════════════════
with tab3:
    st.subheader("📆 تقرير شهري")

    col1, col2 = st.columns(2)
    rep_year  = col1.selectbox("السنة",  list(range(date.today().year, 2022, -1)), key="m_year")
    rep_month = col2.selectbox("الشهر",
                               list(range(1, 13)),
                               format_func=lambda m: MONTH_NAMES[f"{m:02d}"],
                               index=date.today().month - 1,
                               key="m_month")

    _, last_day = calendar.monthrange(rep_year, rep_month)
    s_date_m = f"{rep_year}-{rep_month:02d}-01"
    e_date_m = f"{rep_year}-{rep_month:02d}-{last_day:02d}"

    summary_m = get_summary(s_date_m, e_date_m)
    data_m    = build_money_table(summary_m)

    render_money_breakdown(
        data_m,
        title=f"{MONTH_NAMES[f'{rep_month:02d}']} {rep_year}"
    )

    # Day-by-day breakdown chart
    try:
        import plotly.graph_objects as go
        daily = get_daily_series(s_date_m, e_date_m)
        if daily:
            days    = sorted(daily.keys())
            sales_v = [daily[d].get("SALE", 0)     for d in days]
            exp_v   = [daily[d].get("EXPENSE", 0) +
                       daily[d].get("PURCHASE", 0) +
                       daily[d].get("SALARY", 0)   +
                       daily[d].get("ADVANCE", 0)  +
                       daily[d].get("WITHDRAWAL", 0)
                       for d in days]

            fig = go.Figure()
            fig.add_trace(go.Bar(name="مبيعات", x=days, y=sales_v,
                                  marker_color="#10b981"))
            fig.add_trace(go.Bar(name="مصروفات كلية", x=days, y=exp_v,
                                  marker_color="#ef4444"))
            fig.update_layout(
                barmode="group",
                title=f"المبيعات والمصروفات يومياً — {MONTH_NAMES[f'{rep_month:02d}']} {rep_year}",
                height=350,
                font=dict(family="Cairo, sans-serif"),
                xaxis_title="اليوم",
                yaxis_title="المبلغ (د.ع)",
            )
            st.plotly_chart(fig, use_container_width=True)
    except ImportError:
        pass

    # Export
    txs_m = get_transactions(start_date=s_date_m, end_date=e_date_m)
    if txs_m:
        df = pd.DataFrame(txs_m)[[
            "date","type","amount","category","employee_name","notes"
        ]]
        df.columns = ["التاريخ","النوع","المبلغ","التصنيف","العامل","ملاحظات"]
        df["النوع"] = df["النوع"].map(
            {k: v["label"] for k, v in TRANSACTION_TYPES.items()}
        )
        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            f"📥 تصدير تقرير {MONTH_NAMES[f'{rep_month:02d}']}",
            csv,
            file_name=f"تقرير_{rep_year}_{rep_month:02d}.csv",
            mime="text/csv"
        )


# ══════════════════ TAB 4: ANNUAL REPORT ══════════════════════════════════
with tab4:
    st.subheader("📊 تقرير سنوي")

    rep_year_a = st.selectbox("السنة", list(range(date.today().year, 2022, -1)),
                               key="y_year")

    s_date_y = f"{rep_year_a}-01-01"
    e_date_y = f"{rep_year_a}-12-31"
    summary_y = get_summary(s_date_y, e_date_y)
    data_y    = build_money_table(summary_y)

    render_money_breakdown(data_y, title=f"السنة {rep_year_a} — ملخص كامل")

    # Month-by-month
    st.markdown("---")
    st.markdown("#### 📆 تفصيل شهر بشهر")

    monthly = get_monthly_series(rep_year_a)
    if monthly:
        table_rows = []
        for m_num in [f"{i:02d}" for i in range(1, 13)]:
            m_data = monthly.get(m_num, {})
            s   = m_data.get("SALE",       0)
            p   = m_data.get("PURCHASE",   0)
            e   = m_data.get("EXPENSE",    0)
            sal = m_data.get("SALARY",     0)
            adv = m_data.get("ADVANCE",    0)
            wdr = m_data.get("WITHDRAWAL", 0)
            out = p + e + sal + adv + wdr
            net = s - out
            table_rows.append({
                "الشهر":           MONTH_NAMES[m_num],
                "المبيعات":        f"{s:,.0f}",
                "المشتريات":       f"{p:,.0f}",
                "المصروفات":       f"{e:,.0f}",
                "رواتب+سلف":      f"{sal+adv:,.0f}",
                "سحب مالك":       f"{wdr:,.0f}",
                "صافي الربح":     f"{net:,.0f}",
            })

        st.dataframe(
            pd.DataFrame(table_rows),
            use_container_width=True,
            hide_index=True
        )

        # Annual chart
        try:
            import plotly.graph_objects as go
            months_ar = [MONTH_NAMES[f"{i:02d}"] for i in range(1, 13)]
            s_vals  = [monthly.get(f"{i:02d}", {}).get("SALE", 0) for i in range(1, 13)]
            n_vals  = [
                monthly.get(f"{i:02d}", {}).get("SALE", 0) -
                sum(monthly.get(f"{i:02d}", {}).get(t, 0)
                    for t in ["PURCHASE","EXPENSE","SALARY","ADVANCE","WITHDRAWAL"])
                for i in range(1, 13)
            ]
            fig = go.Figure()
            fig.add_trace(go.Bar(name="المبيعات",    x=months_ar, y=s_vals,
                                  marker_color="#10b981"))
            fig.add_trace(go.Bar(name="صافي الربح",  x=months_ar, y=n_vals,
                                  marker_color="#6366f1"))
            fig.update_layout(
                barmode="group",
                title=f"المبيعات وصافي الربح شهرياً — {rep_year_a}",
                height=380,
                font=dict(family="Cairo, sans-serif"),
            )
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            pass

        # Export
        df_y = pd.DataFrame(table_rows)
        csv_y = df_y.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            f"📥 تصدير التقرير السنوي {rep_year_a}",
            csv_y,
            file_name=f"تقرير_سنوي_{rep_year_a}.csv",
            mime="text/csv"
        )
    else:
        st.info(f"لا توجد بيانات مسجلة لسنة {rep_year_a}")

logout_button()
