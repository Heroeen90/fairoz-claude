"""
pages/9_⚙️_الإعدادات.py — إعدادات النظام
Settings: PIN change, backup/restore, store info
"""

import streamlit as st
import json
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import get_setting, set_setting, export_backup, import_backup
from common import apply_rtl_style, require_auth, fmt, logout_button

st.set_page_config(page_title="الإعدادات — محل فيروز", page_icon="⚙️", layout="wide")
apply_rtl_style()
require_auth()

st.title("⚙️ إعدادات النظام")

tab1, tab2, tab3 = st.tabs([
    "🏪 معلومات المحل",
    "🔐 الأمان",
    "💾 النسخ الاحتياطي",
])


# ═══════════════════ TAB 1: STORE INFO ════════════════════════════════════
with tab1:
    st.subheader("🏪 معلومات المحل")

    with st.form("store_info_form"):
        store_name = st.text_input(
            "اسم المحل",
            value=get_setting("store_name", "محل فيروز")
        )
        owner_name = st.text_input(
            "اسم صاحب المحل",
            value=get_setting("owner_name", "تحسين")
        )
        currency = st.text_input(
            "رمز العملة",
            value=get_setting("currency", "د.ع"),
            max_chars=10
        )

        if st.form_submit_button("💾 حفظ المعلومات", type="primary",
                                  use_container_width=True):
            set_setting("store_name", store_name)
            set_setting("owner_name", owner_name)
            set_setting("currency",   currency)
            st.success("✅ تم حفظ المعلومات بنجاح")
            st.rerun()

    st.markdown("---")
    st.markdown("#### ℹ️ معلومات النظام")
    st.markdown(f"""
    | المعلومة | القيمة |
    |---|---|
    | اسم النظام | نظام إدارة محل فيروز |
    | الإصدار | 1.0.0 |
    | قاعدة البيانات | SQLite (fairoz.db) |
    | التاريخ الحالي | {date.today().strftime('%d/%m/%Y')} |
    """)


# ═══════════════════ TAB 2: SECURITY ══════════════════════════════════════
with tab2:
    st.subheader("🔐 تغيير الرقم السري")
    st.caption("الرقم السري الحالي مطلوب للتحقق قبل التغيير")

    with st.form("pin_form", clear_on_submit=True):
        current_pin = st.text_input("🔑 الرقم السري الحالي", type="password",
                                     max_chars=20)
        new_pin     = st.text_input("🆕 الرقم السري الجديد", type="password",
                                     max_chars=20, placeholder="4 أرقام على الأقل")
        confirm_pin = st.text_input("✅ تأكيد الرقم السري الجديد", type="password",
                                     max_chars=20)

        submitted = st.form_submit_button("💾 تغيير الرقم السري", type="primary",
                                          use_container_width=True)
        if submitted:
            stored = get_setting("pin", "1234")
            if current_pin != stored:
                st.error("❌ الرقم السري الحالي غير صحيح")
            elif len(new_pin) < 4:
                st.error("⚠️ الرقم السري الجديد يجب أن يكون 4 أرقام على الأقل")
            elif new_pin != confirm_pin:
                st.error("❌ تأكيد الرقم السري لا يطابق الرقم الجديد")
            else:
                set_setting("pin", new_pin)
                st.success("✅ تم تغيير الرقم السري بنجاح")

    st.markdown("---")
    st.markdown("#### 💡 نصائح للأمان")
    st.markdown("""
    - استخدم رقماً سرياً لا يقل عن 4 أرقام
    - لا تشارك الرقم السري مع أحد
    - غيّر الرقم السري بشكل دوري
    - احتفظ بنسخة احتياطية من البيانات أسبوعياً
    """)


# ═══════════════════ TAB 3: BACKUP / RESTORE ══════════════════════════════
with tab3:
    col_exp, col_imp = st.columns(2)

    # ── Export ──────────────────────────────────────────────────────────────
    with col_exp:
        st.subheader("📤 تصدير نسخة احتياطية")
        st.markdown("""
        تصدير جميع بيانات النظام كملف JSON يمكن حفظه بأمان.
        
        **تشمل النسخة الاحتياطية:**
        - جميع المعاملات المالية
        - بيانات العمال
        - سجلات الديون
        - الإعدادات
        """)

        if st.button("📥 إنشاء نسخة احتياطية", type="primary",
                     use_container_width=True):
            try:
                backup_json = export_backup()
                backup_data = json.loads(backup_json)
                tx_count  = len(backup_data.get("transactions", []))
                emp_count = len(backup_data.get("employees", []))

                st.success(
                    f"✅ جاهز للتنزيل — "
                    f"{tx_count} معاملة | {emp_count} عمال"
                )

                filename = f"fairoz_backup_{date.today().isoformat()}.json"
                st.download_button(
                    label="⬇️ تنزيل النسخة الاحتياطية",
                    data=backup_json.encode("utf-8"),
                    file_name=filename,
                    mime="application/json",
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"❌ خطأ: {e}")

    # ── Import ──────────────────────────────────────────────────────────────
    with col_imp:
        st.subheader("📥 استعادة نسخة احتياطية")
        st.warning("""
        ⚠️ **تحذير مهم:**
        
        استعادة النسخة الاحتياطية ستحذف جميع البيانات الحالية
        وتستبدلها بالبيانات المستعادة.
        
        تأكد من صحة الملف قبل الاستعادة.
        """)

        uploaded = st.file_uploader(
            "اختر ملف النسخة الاحتياطية (.json)",
            type=["json"],
            key="backup_file"
        )

        if uploaded is not None:
            try:
                content = uploaded.read().decode("utf-8")
                data    = json.loads(content)
                tx_c    = len(data.get("transactions", []))
                emp_c   = len(data.get("employees", []))
                exp_at  = data.get("exported_at", "غير محدد")

                st.info(
                    f"📋 الملف يحتوي على: {tx_c} معاملة | {emp_c} عمال\n"
                    f"📅 تاريخ التصدير: {exp_at[:10] if exp_at != 'غير محدد' else 'غير محدد'}"
                )

                confirm = st.checkbox(
                    "✅ أفهم أن هذا سيحذف البيانات الحالية وأريد الاستمرار"
                )

                if confirm:
                    if st.button("🔄 استعادة الآن", type="primary",
                                 use_container_width=True):
                        ok, msg = import_backup(content)
                        if ok:
                            st.success(msg)
                            st.balloons()
                        else:
                            st.error(msg)

            except json.JSONDecodeError:
                st.error("❌ الملف تالف أو ليس ملف JSON صحيح")
            except Exception as e:
                st.error(f"❌ خطأ في قراءة الملف: {e}")

    # ── Auto backup reminder ────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### ⏰ تذكير النسخ الاحتياطي")
    st.info(
        "💡 **توصية:** احتفظ بنسخة احتياطية أسبوعية على الأقل. "
        "احفظ الملف في مكانين مختلفين (هاتفك + بريد إلكتروني)."
    )

logout_button()
