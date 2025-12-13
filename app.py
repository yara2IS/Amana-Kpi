"""
لوحة مؤشرات الأداء - مع قاعدة بيانات Turso السحابية
"""

import streamlit as st
import pandas as pd
import libsql_experimental as libsql
import plotly.graph_objects as go
import os

# إعداد الصفحة
st.set_page_config(
    page_title="لوحة مؤشرات الأداء",
    page_icon="LOGOS-01",
    layout="wide",
    initial_sidebar_state="expanded"
)

# إعدادات Turso
TURSO_DATABASE_URL = st.secrets.get("TURSO_DATABASE_URL", "")
TURSO_AUTH_TOKEN = st.secrets.get("TURSO_AUTH_TOKEN", "")

# التنسيقات CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&display=swap');
    
    * { font-family: 'Cairo', sans-serif !important; }
    
    .main .block-container { direction: rtl; text-align: right; }
    .main { direction: rtl; }
    h1 {text-align:center}
    h2, h3, p, div, label { direction: rtl; text-align: right; }
    
    h1 { color: #065f46; font-weight: 900; }
    h2 { color: #065f46; border-bottom: 3px solid #10b981; padding-bottom: 10px; }
    h3 { color: #047857; }
    
    section[data-testid="stSidebar"] {
        right: 0 !important;
        left: auto !important;
        direction: rtl;
        text-align: right;
        background: linear-gradient(180deg, #f0fdf4 0%, #dcfce7 100%);
        border-left: 3px solid #10b981 !important;
        border-right: none !important;
    }
    
    section[data-testid="stSidebar"][aria-expanded="false"] {
        min-width: 0 !important;
        width: 0 !important;
        overflow: hidden !important;
        border: none !important;
    }
    
    [data-testid="collapsedControl"] {
        font-size: 0 !important;
        color: transparent !important;
        border: none !important;
    }
    
    [data-testid="collapsedControl"]::before {
        content: "☰" !important;
        font-size: 1.8rem !important;
        color: #065f46 !important;
    }
    
    .stButton > button {
        width: 100%;
        background: linear-gradient(135deg, #059669, #10b981);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 12px;
        font-weight: 700;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #047857, #059669);
    }
    
    .pillar-btn button {
        background: white !important;
        color: #065f46 !important;
        border: 2px solid #d1fae5 !important;
        height: 100px !important;
        min-height: 100px !important;
        max-height: 100px !important;
        font-size: 0.85rem !important;
        padding: 10px 5px !important;
    }
    
    .pillar-btn button:hover {
        background: #f0fdf4 !important;
        border-color: #10b981 !important;
    }
    
    [data-testid="stMetricValue"] { color: #065f46; font-weight: 900; }
    [data-testid="stMetricLabel"] { color: #047857; font-weight: 600; }
    
    .card {
        background: white;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
        border-right: 4px solid #10b981;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    
    .badge {
        display: inline-block;
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    
    .badge-green { background: #d1fae5; color: #065f46; }
    .badge-yellow { background: #fef3c7; color: #92400e; }
    .badge-red { background: #fee2e2; color: #dc2626; }
    
    .roof {
        background: linear-gradient(135deg, #065f46, #047857);
        height: 100px;
        clip-path: polygon(50% 0%, 0% 100%, 100% 100%);
    }
    
    .house-title {
        background: #065f46;
        color: white;
        text-align: center;
        padding: 15px;
        font-size: 1.2rem;
        font-weight: 700;
    }
    
    .section-title {
        background: #f0fdf4;
        color: #065f46;
        text-align: center;
        padding: 10px;
        font-weight: 700;
        border: 1px solid #d1fae5;
        margin: 10px 0;
        border-radius: 8px;
    }
    
    .header {
        background: linear-gradient(135deg, #065f46, #047857, #059669);
        border-radius: 12px;
        padding: 25px;
        margin-bottom: 30px;
        text-align: center;
    }
    
    .header h1 { color: white !important; margin: 0; font-size: 2rem; }
    
    .nav-path {
        background: #f0fdf4;
        padding: 12px 20px;
        border-radius: 8px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

# قاعدة البيانات
def get_db():
    if not TURSO_DATABASE_URL or not TURSO_AUTH_TOKEN:
        return None
    try:
        conn = libsql.connect("local.db", sync_url=TURSO_DATABASE_URL, auth_token=TURSO_AUTH_TOKEN)
        conn.sync()
        return conn
    except Exception as e:
        st.error(f"خطأ في الاتصال: {e}")
        return None

def init_database():
    conn = get_db()
    if not conn:
        return
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pillars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            pillar_type TEXT DEFAULT 'ركيزة'
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pillar_id INTEGER,
            name TEXT NOT NULL,
            description TEXT,
            unit TEXT,
            frequency TEXT,
            polarity TEXT DEFAULT 'تصاعدي',
            responsible_entity TEXT,
            FOREIGN KEY (pillar_id) REFERENCES pillars(id)
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS measurements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            indicator_id INTEGER,
            year INTEGER,
            quarter TEXT,
            actual_value REAL,
            target_value REAL,
            achievement_rate REAL,
            status TEXT,
            FOREIGN KEY (indicator_id) REFERENCES indicators(id)
        )
    """)
    
    conn.commit()
    conn.sync()

init_database()

def get_indicators():
    conn = get_db()
    if not conn:
        return None
    
    query = """
        SELECT p.name as pillar, i.id, i.name, i.description, i.unit, 
               i.frequency, i.polarity, i.responsible_entity,
               m.actual_value as current_value, m.target_value as target, 
               m.achievement_rate, m.status
        FROM indicators i
        JOIN pillars p ON i.pillar_id = p.id
        LEFT JOIN measurements m ON i.id = m.indicator_id
        AND m.id = (
            SELECT m2.id FROM measurements m2 
            WHERE m2.indicator_id = i.id 
            ORDER BY m2.year DESC, 
                CASE m2.quarter 
                    WHEN 'Q4' THEN 4 WHEN 'Q3' THEN 3 
                    WHEN 'Q2' THEN 2 WHEN 'Q1' THEN 1 
                END DESC
            LIMIT 1
        )
        ORDER BY p.name, i.name
    """
    
    results = conn.execute(query).fetchall()
    columns = ['pillar', 'id', 'name', 'description', 'unit', 'frequency', 
               'polarity', 'responsible_entity', 'current_value', 'target', 
               'achievement_rate', 'status']
    return pd.DataFrame(results, columns=columns)

def get_quarterly(indicator_id):
    conn = get_db()
    if not conn:
        return []
    
    results = conn.execute("""
        SELECT year, quarter, actual_value, target_value
        FROM measurements 
        WHERE indicator_id = ? AND actual_value IS NOT NULL
        ORDER BY year, CASE quarter WHEN 'Q1' THEN 1 WHEN 'Q2' THEN 2 WHEN 'Q3' THEN 3 WHEN 'Q4' THEN 4 END
    """, (int(indicator_id),)).fetchall()
    return [{'period': f"{r[1]} {r[0]}", 'actual': r[2], 'target': r[3]} for r in results]

def get_yearly(indicator_id):
    conn = get_db()
    if not conn:
        return None
    result = conn.execute("""
        SELECT AVG(achievement_rate) FROM measurements 
        WHERE indicator_id = ? AND actual_value IS NOT NULL
    """, (int(indicator_id),)).fetchone()
    return result[0] if result and result[0] else None

def get_stats(df, pillar):
    data = df[df['pillar'] == pillar]
    total = len(data)
    rates = data['achievement_rate'].dropna()
    avg = rates.mean() if len(rates) > 0 else None
    achieved = len(data[data['status'] == 'محقق'])
    return {'total': total, 'avg': avg, 'achieved': achieved}

def status_badge(status):
    if pd.isna(status) or status is None:
        return '<span class="badge badge-yellow">غير محدد</span>'
    s = str(status).lower()
    if 'غير' in s and 'محقق' in s:
        return f'<span class="badge badge-red">{status}</span>'
    elif 'محقق' in s:
        return f'<span class="badge badge-green">{status}</span>'
    elif 'قريب' in s:
        return f'<span class="badge badge-yellow">{status}</span>'
    return f'<span class="badge badge-red">{status}</span>'

def line_chart(data):
    if not data:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[d['period'] for d in data],
        y=[d['actual'] for d in data],
        mode='lines+markers',
        name='الفعلي',
        line=dict(color='#10b981', width=3),
        marker=dict(size=10),
        fill='tozeroy',
        fillcolor='rgba(16,185,129,0.1)'
    ))
    targets = [d['target'] for d in data]
    if any(t is not None for t in targets):
        fig.add_trace(go.Scatter(
            x=[d['period'] for d in data],
            y=targets,
            mode='lines+markers',
            name='المستهدف',
            line=dict(color='#065f46', width=2, dash='dash'),
            marker=dict(size=8)
        ))
    fig.update_layout(
        title=dict(text='الأداء الربع سنوي', x=0.5),
        height=400,
        plot_bgcolor='white',
        legend=dict(orientation='h', y=1.1, x=0.5, xanchor='center')
    )
    return fig

def pie_chart(df):
    counts = {'محقق': 0, 'قريب من الهدف': 0, 'غير محقق': 0}
    for status in df['status']:
        if pd.isna(status):
            continue
        s = str(status).lower()
        if 'غير' in s and 'محقق' in s:
            counts['غير محقق'] += 1
        elif 'محقق' in s:
            counts['محقق'] += 1
        elif 'قريب' in s:
            counts['قريب من الهدف'] += 1
        else:
            counts['غير محقق'] += 1
    
    colors = ['#10b981', '#f59e0b', '#ef4444']
    fig = go.Figure(data=[go.Pie(
        labels=list(counts.keys()),
        values=list(counts.values()),
        hole=0.5,
        marker=dict(colors=colors),
        textinfo='label+percent'
    )])
    fig.add_annotation(text=f'<b>{sum(counts.values())}</b><br>مؤشر', x=0.5, y=0.5, showarrow=False)
    fig.update_layout(title=dict(text='توزيع الحالات', x=0.5), height=350)
    return fig

# حالة التطبيق
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'pillar' not in st.session_state:
    st.session_state.pillar = None
if 'indicator' not in st.session_state:
    st.session_state.indicator = None

# الشريط الجانبي
with st.sidebar:
    st.markdown("## 📊 لوحة المؤشرات")
    st.markdown("---")
    
    conn = get_db()
    if conn:
        st.success("متصل بقاعدة البيانات ☁️")
        p = conn.execute("SELECT COUNT(*) FROM pillars").fetchone()[0]
        i = conn.execute("SELECT COUNT(*) FROM indicators").fetchone()[0]
        m = conn.execute("SELECT COUNT(*) FROM measurements").fetchone()[0]
        
        c1, c2 = st.columns(2)
        c1.metric("الركائز", p)
        c2.metric("القياسات", m)
        st.metric("المؤشرات", i)
    else:
        st.error("غير متصل بقاعدة البيانات")
    
    st.markdown("---")
    
    if st.button("🏠 الصفحة الرئيسية", use_container_width=True):
        st.session_state.page = 'home'
        st.session_state.pillar = None
        st.session_state.indicator = None
        st.rerun()
    
    if st.button("⚙️ إدارة البيانات", use_container_width=True):
        st.session_state.page = 'admin'
        st.rerun()

# العنوان الرئيسي
st.markdown('<div class="header"><h1>لوحة معلومات مؤشرات الأداء الرئيسية</h1></div>', unsafe_allow_html=True)

# صفحة الإدارة
if st.session_state.page == 'admin':
    st.markdown('<div class="nav-path">الرئيسية ‹ <b>إدارة البيانات</b></div>', unsafe_allow_html=True)
    st.markdown("## ⚙️ إدارة البيانات")
    
    tab1, tab2, tab3, tab4 = st.tabs(["📝 تحديث القياسات", "➕ إضافة مؤشر", "🏛️ إضافة ركيزة", "📋 عرض البيانات"])
    
    with tab1:
        st.markdown("### تحديث قياسات المؤشرات")
        conn = get_db()
        if conn:
            indicators_list = conn.execute("SELECT id, name FROM indicators ORDER BY name").fetchall()
            if indicators_list:
                indicator_options = {row[1]: row[0] for row in indicators_list}
                selected_indicator = st.selectbox("اختر المؤشر", list(indicator_options.keys()))
                
                if selected_indicator:
                    indicator_id = indicator_options[selected_indicator]
                    st.markdown("---")
                    
                    c1, c2 = st.columns(2)
                    with c1:
                        year = st.number_input("السنة", min_value=2020, max_value=2030, value=2024)
                        quarter = st.selectbox("الربع", ["Q1", "Q2", "Q3", "Q4"])
                    with c2:
                        actual_value = st.number_input("القيمة الفعلية", value=0.0, format="%.2f")
                        target_value = st.number_input("القيمة المستهدفة", value=0.0, format="%.2f")
                    
                    if st.button("💾 حفظ القياس", type="primary"):
                        achievement = (actual_value / target_value * 100) if target_value > 0 else 0
                        status = "محقق" if achievement >= 100 else ("قريب من الهدف" if achievement >= 80 else "غير محقق")
                        
                        existing = conn.execute("SELECT id FROM measurements WHERE indicator_id = ? AND year = ? AND quarter = ?", 
                                               (indicator_id, year, quarter)).fetchone()
                        if existing:
                            conn.execute("UPDATE measurements SET actual_value = ?, target_value = ?, achievement_rate = ?, status = ? WHERE id = ?",
                                        (actual_value, target_value, achievement, status, existing[0]))
                        else:
                            conn.execute("INSERT INTO measurements (indicator_id, year, quarter, actual_value, target_value, achievement_rate, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                        (indicator_id, year, quarter, actual_value, target_value, achievement, status))
                        conn.commit()
                        conn.sync()
                        st.success("✅ تم حفظ القياس!")
                        st.rerun()
                    
                    st.markdown("---")
                    st.markdown("#### القياسات الحالية")
                    measurements = conn.execute("SELECT id, year, quarter, actual_value, target_value, achievement_rate FROM measurements WHERE indicator_id = ? ORDER BY year DESC, quarter DESC", (indicator_id,)).fetchall()
                    
                    if measurements:
                        mdf = pd.DataFrame(measurements, columns=['id', 'السنة', 'الربع', 'الفعلي', 'المستهدف', 'الإنجاز'])
                        st.dataframe(mdf[['السنة', 'الربع', 'الفعلي', 'المستهدف', 'الإنجاز']], use_container_width=True)
                        
                        delete_options = {f"{row[1]} - {row[2]}": row[0] for row in measurements}
                        selected_delete = st.selectbox("اختر قياس للحذف", list(delete_options.keys()))
                        if st.button("🗑️ حذف القياس"):
                            conn.execute("DELETE FROM measurements WHERE id = ?", (delete_options[selected_delete],))
                            conn.commit()
                            conn.sync()
                            st.success("✅ تم الحذف!")
                            st.rerun()
            else:
                st.warning("لا توجد مؤشرات - أضف مؤشرات أولاً")
    
    with tab2:
        st.markdown("### إضافة مؤشر جديد")
        conn = get_db()
        if conn:
            pillars_list = conn.execute("SELECT id, name FROM pillars ORDER BY name").fetchall()
            if pillars_list:
                pillar_options = {row[1]: row[0] for row in pillars_list}
                selected_pillar = st.selectbox("اختر الركيزة", list(pillar_options.keys()))
                
                indicator_name = st.text_input("اسم المؤشر")
                description = st.text_area("الوصف")
                
                c1, c2 = st.columns(2)
                with c1:
                    unit = st.text_input("وحدة القياس", value="نسبة مئوية")
                    frequency = st.selectbox("دورية القياس", ["ربع سنوي", "شهري", "سنوي"])
                with c2:
                    polarity = st.selectbox("اتجاه المؤشر", ["تصاعدي", "تنازلي"])
                    responsible = st.text_input("الجهة المسؤولة")
                
                if st.button("➕ إضافة المؤشر", type="primary"):
                    if indicator_name:
                        conn.execute("INSERT INTO indicators (pillar_id, name, description, unit, frequency, polarity, responsible_entity) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                    (pillar_options[selected_pillar], indicator_name, description, unit, frequency, polarity, responsible))
                        conn.commit()
                        conn.sync()
                        st.success("✅ تم إضافة المؤشر!")
                        st.rerun()
                    else:
                        st.warning("أدخل اسم المؤشر")
                
                st.markdown("---")
                st.markdown("### حذف مؤشر")
                indicators_del = conn.execute("SELECT id, name FROM indicators ORDER BY name").fetchall()
                if indicators_del:
                    del_options = {row[1]: row[0] for row in indicators_del}
                    selected_del = st.selectbox("اختر مؤشر للحذف", list(del_options.keys()), key="del_ind")
                    st.warning("⚠️ سيتم حذف المؤشر وقياساته!")
                    if st.button("🗑️ حذف المؤشر"):
                        conn.execute("DELETE FROM measurements WHERE indicator_id = ?", (del_options[selected_del],))
                        conn.execute("DELETE FROM indicators WHERE id = ?", (del_options[selected_del],))
                        conn.commit()
                        conn.sync()
                        st.success("✅ تم الحذف!")
                        st.rerun()
            else:
                st.warning("لا توجد ركائز - أضف ركائز أولاً")
    
    with tab3:
        st.markdown("### إضافة ركيزة جديدة")
        pillar_name = st.text_input("اسم الركيزة")
        pillar_type = st.selectbox("نوع الركيزة", ["ركيزة", "ممكن"])
        
        if st.button("➕ إضافة الركيزة", type="primary"):
            if pillar_name:
                conn = get_db()
                conn.execute("INSERT INTO pillars (name, pillar_type) VALUES (?, ?)", (pillar_name, pillar_type))
                conn.commit()
                conn.sync()
                st.success("✅ تم إضافة الركيزة!")
                st.rerun()
            else:
                st.warning("أدخل اسم الركيزة")
        
        st.markdown("---")
        st.markdown("### حذف ركيزة")
        conn = get_db()
        if conn:
            pillars_del = conn.execute("SELECT id, name FROM pillars ORDER BY name").fetchall()
            if pillars_del:
                del_options = {row[1]: row[0] for row in pillars_del}
                selected_del = st.selectbox("اختر ركيزة للحذف", list(del_options.keys()), key="del_pil")
                st.warning("⚠️ سيتم حذف الركيزة ومؤشراتها!")
                if st.button("🗑️ حذف الركيزة"):
                    pil_id = del_options[selected_del]
                    conn.execute("DELETE FROM measurements WHERE indicator_id IN (SELECT id FROM indicators WHERE pillar_id = ?)", (pil_id,))
                    conn.execute("DELETE FROM indicators WHERE pillar_id = ?", (pil_id,))
                    conn.execute("DELETE FROM pillars WHERE id = ?", (pil_id,))
                    conn.commit()
                    conn.sync()
                    st.success("✅ تم الحذف!")
                    st.rerun()
    
    with tab4:
        st.markdown("### عرض البيانات")
        conn = get_db()
        if conn:
            view_option = st.selectbox("اختر", ["الركائز", "المؤشرات", "القياسات"])
            
            if view_option == "الركائز":
                data = conn.execute("SELECT id, name, pillar_type FROM pillars").fetchall()
                df_view = pd.DataFrame(data, columns=['id', 'الاسم', 'النوع']) if data else pd.DataFrame()
            elif view_option == "المؤشرات":
                data = conn.execute("SELECT i.id, p.name, i.name, i.unit FROM indicators i JOIN pillars p ON i.pillar_id = p.id").fetchall()
                df_view = pd.DataFrame(data, columns=['id', 'الركيزة', 'المؤشر', 'الوحدة']) if data else pd.DataFrame()
            else:
                data = conn.execute("SELECT m.id, i.name, m.year, m.quarter, m.actual_value, m.target_value FROM measurements m JOIN indicators i ON m.indicator_id = i.id ORDER BY m.year DESC").fetchall()
                df_view = pd.DataFrame(data, columns=['id', 'المؤشر', 'السنة', 'الربع', 'الفعلي', 'المستهدف']) if data else pd.DataFrame()
            
            if len(df_view) > 0:
                st.dataframe(df_view, use_container_width=True)
                csv = df_view.to_csv(index=False).encode('utf-8-sig')
                st.download_button("📥 تحميل CSV", csv, f"{view_option}.csv", "text/csv")
            else:
                st.info("لا توجد بيانات")

# الصفحة الرئيسية
elif st.session_state.page == 'home':
    df = get_indicators()
    
    if df is None or len(df) == 0:
        st.warning("لا توجد بيانات - يرجى إضافة ركائز ومؤشرات من صفحة الإدارة")
        if st.button("الذهاب لصفحة الإدارة"):
            st.session_state.page = 'admin'
            st.rerun()
    else:
        st.markdown('<div class="roof"></div>', unsafe_allow_html=True)
        st.markdown('<div class="house-title">البيت الاستراتيجي لأمانة منطقة المدينة المنورة</div>', unsafe_allow_html=True)
        
        st.markdown('<div class="section-title">الركائز الأساسية</div>', unsafe_allow_html=True)
        
        conn = get_db()
        if conn:
            pillars = conn.execute("SELECT name FROM pillars WHERE pillar_type = 'ركيزة' ORDER BY id").fetchall()
            enablers = conn.execute("SELECT name FROM pillars WHERE pillar_type = 'ممكن' ORDER BY id").fetchall()
            
            if pillars:
                cols = st.columns(len(pillars) if len(pillars) <= 5 else 5)
                for i, p in enumerate(pillars[:5]):
                    with cols[i]:
                        st.markdown('<div class="pillar-btn">', unsafe_allow_html=True)
                        if st.button(p[0], key=f"p{i}", use_container_width=True):
                            st.session_state.page = 'pillar'
                            st.session_state.pillar = p[0]
                            st.rerun()
                        st.markdown('</div>', unsafe_allow_html=True)
            
            if enablers:
                st.markdown('<div class="section-title">الممكنات</div>', unsafe_allow_html=True)
                cols = st.columns(len(enablers) if len(enablers) <= 3 else 3)
                for i, e in enumerate(enablers[:3]):
                    with cols[i]:
                        st.markdown('<div class="pillar-btn">', unsafe_allow_html=True)
                        if st.button(e[0], key=f"e{i}", use_container_width=True):
                            st.session_state.page = 'pillar'
                            st.session_state.pillar = e[0]
                            st.rerun()
                        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("## 📊 الركائز والممكنات")
        
        conn = get_db()
        if conn:
            all_pillars = conn.execute("SELECT name FROM pillars ORDER BY id").fetchall()
            for pillar_row in all_pillars:
                pillar = pillar_row[0]
                stats = get_stats(df, pillar)
                avg = f"{stats['avg']:.1f}%" if stats['avg'] else "-"
                
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"""
                    <div class="card">
                        <div style="font-size:1.3rem; font-weight:700; color:#065f46; margin-bottom:10px">{pillar}</div>
                        <div style="display:flex; gap:30px">
                            <div><span style="color:#6b7280">المؤشرات:</span> <b>{stats['total']}</b></div>
                            <div><span style="color:#6b7280">متوسط الأداء:</span> <b>{avg}</b></div>
                            <div><span style="color:#6b7280">محققة:</span> <b>{stats['achieved']}</b></div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                with c2:
                    if st.button("عرض", key=f"v_{pillar}"):
                        st.session_state.page = 'pillar'
                        st.session_state.pillar = pillar
                        st.rerun()

# صفحة الركيزة
elif st.session_state.page == 'pillar':
    df = get_indicators()
    pillar = st.session_state.pillar
    data = df[df['pillar'] == pillar].reset_index(drop=True)
    
    st.markdown(f'<div class="nav-path">الرئيسية ‹ <b>{pillar}</b></div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns([5, 1])
    with c1:
        st.markdown(f"## {pillar}")
    with c2:
        if st.button("🔙 رجوع"):
            st.session_state.page = 'home'
            st.session_state.pillar = None
            st.rerun()
    
    stats = get_stats(df, pillar)
    c1, c2, c3 = st.columns(3)
    c1.metric("عدد المؤشرات", stats['total'])
    c2.metric("متوسط الأداء", f"{stats['avg']:.1f}%" if stats['avg'] else "-")
    c3.metric("محققة", stats['achieved'])
    
    if len(data) > 0:
        st.markdown("---")
        _, center, _ = st.columns([1, 2, 1])
        with center:
            st.plotly_chart(pie_chart(data), use_container_width=True)
        
        st.markdown("### قائمة المؤشرات")
        for idx, row in data.iterrows():
            name = row['name'] if pd.notna(row['name']) else f'مؤشر {idx}'
            ach = f"{row['achievement_rate']:.1f}%" if pd.notna(row['achievement_rate']) else "-"
            badge = status_badge(row['status'])
            
            c1, c2 = st.columns([5, 1])
            with c1:
                st.markdown(f"""
                <div class="card" style="display:flex; justify-content:space-between; align-items:center">
                    <div style="flex:1; font-weight:700; color:#065f46">{name}</div>
                    <div style="margin:0 15px"><b>{ach}</b></div>
                    <div>{badge}</div>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                if st.button("التفاصيل", key=f"d_{idx}"):
                    st.session_state.page = 'indicator'
                    st.session_state.indicator = idx
                    st.rerun()
    else:
        st.info("لا توجد مؤشرات لهذه الركيزة")

# صفحة المؤشر
elif st.session_state.page == 'indicator':
    df = get_indicators()
    pillar = st.session_state.pillar
    data = df[df['pillar'] == pillar].reset_index(drop=True)
    idx = st.session_state.indicator
    row = data.iloc[idx]
    
    name = row['name'] if pd.notna(row['name']) else f'مؤشر {idx}'
    
    st.markdown(f'<div class="nav-path">الرئيسية ‹ {pillar} ‹ <b>{name[:30]}...</b></div>', unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns([4, 1, 1])
    with c1:
        st.markdown("## تفاصيل المؤشر")
    with c2:
        if st.button("🔙 للركيزة"):
            st.session_state.page = 'pillar'
            st.session_state.indicator = None
            st.rerun()
    with c3:
        if st.button("🏠 الرئيسية"):
            st.session_state.page = 'home'
            st.session_state.pillar = None
            st.session_state.indicator = None
            st.rerun()
    
    badge = status_badge(row['status'])
    st.markdown(f"""
    <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center">
            <div style="font-size:1.2rem; font-weight:700; color:#065f46">{name}</div>
            <div>{badge}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### معلومات المؤشر")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="card"><b>الوصف:</b><br>{row["description"] or "-"}</div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="card"><b>وحدة القياس:</b><br>{row["unit"] or "-"}</div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="card"><b>الدورية:</b><br>{row["frequency"] or "-"}</div>', unsafe_allow_html=True)
    
    st.markdown("### الأداء")
    yearly = get_yearly(row['id'])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("الأداء الحالي", f"{row['current_value']:.2f}" if pd.notna(row['current_value']) else "-")
    c2.metric("المستهدف", f"{row['target']:.2f}" if pd.notna(row['target']) else "-")
    c3.metric("نسبة الإنجاز", f"{row['achievement_rate']:.1f}%" if pd.notna(row['achievement_rate']) else "-")
    c4.metric("الأداء السنوي", f"{yearly:.1f}%" if yearly else "-")
    
    quarterly = get_quarterly(row['id'])
    if quarterly:
        st.markdown("### الأداء الربع سنوي")
        st.plotly_chart(line_chart(quarterly), use_container_width=True)
