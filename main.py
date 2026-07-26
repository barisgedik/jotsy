import streamlit as st
from datetime import datetime, timedelta
from supabase import create_client, Client

# ==========================================
# 🌐 BULUT VERİTABANI BAĞLANTISI (SUPABASE)
# ==========================================
SUPABASE_URL = "https://gllsbzchjycsxutwrrnp.supabase.co/"
SUPABASE_KEY = "sb_publishable_K8MJDU6NTqWem6Xvt9E6QA_CkIMzyfY"

CLEAN_URL = SUPABASE_URL.strip().replace("/rest/v1", "").replace("/auth/v1", "").rstrip("/")

@st.cache_resource
def get_supabase_client() -> Client:
    return create_client(CLEAN_URL, SUPABASE_KEY)

try:
    supabase = get_supabase_client()
except Exception as e:
    st.error(f"Supabase Bağlantı Hatası: {e}")

# Sayfa Konfigürasyonu
st.set_page_config(
    page_title="Jotsy Cloud - Web",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 🔤 ÇİFT YÖNLÜ AKILLI ARAMA MOTORU
# ==========================================
def normalize_text(text):
    if not text:
        return "", ""
    text = str(text)
    text_norm = text.replace("İ", "i").replace("I", "ı").replace("Ş", "ş").replace("Ğ", "ğ").replace("Ü", "ü").replace("Ö", "ö").replace("Ç", "ç").lower()
    rep = {"i": "i", "ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c"}
    text_ascii = "".join(rep.get(ch, ch) for ch in text_norm)
    return text_norm, text_ascii

def matches_query(query, *fields):
    if not query:
        return True
    q_norm, q_ascii = normalize_text(query)
    combined = " ".join(str(f) for f in fields if f)
    c_norm, c_ascii = normalize_text(combined)
    return (q_norm in c_norm) or (q_ascii in c_ascii)

# ==========================================
# 🔑 OTURUM / SESSION YÖNETİMİ
# ==========================================
if "user_session" not in st.session_state:
    st.session_state["user_session"] = None

# ==========================================
# 🚪 GİRİŞ / KAYIT EKRANI
# ==========================================
def render_auth_screen():
    st.title("📝 JOTSY CLOUD")
    st.caption("Bulut Senkronizasyonlu Görev & Plan Yönetimi")
    
    tab_login, tab_register = st.tabs(["🔑 Giriş Yap", "📝 Kaydol"])
    
    with tab_login:
        with st.form("login_form"):
            email = st.text_input("E-posta Adresi", placeholder="ornek@email.com")
            password = st.text_input("Şifre", type="password", placeholder="••••••••")
            submit_login = st.form_submit_button("Giriş Yap", use_container_width=True)
            
            if submit_login:
                if not email or not password:
                    st.warning("Lütfen e-posta ve şifrenizi girin.")
                else:
                    try:
                        res = supabase.auth.sign_in_with_password({"email": email, "password": password})
                        st.session_state["user_session"] = res.session
                        st.success("Giriş başarılı!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Giriş Yapılamadı: {str(e)}")

    with tab_register:
        with st.form("register_form"):
            reg_email = st.text_input("E-posta Adresi (*)", placeholder="ornek@email.com")
            reg_password = st.text_input("Şifre (*)", type="password", placeholder="••••••••")
            reg_phone = st.text_input("Telefon Numarası (İsteğe Bağlı)", placeholder="05XX XXX XX XX")
            
            st.write("Jotsy'yi ne için kullanıyorsunuz? (*)")
            chk_kendim = st.checkbox("Kendim için")
            chk_isim = st.checkbox("İşim için")
            
            submit_reg = st.form_submit_button("Jotsy Hesabı Oluştur", use_container_width=True)
            
            if submit_reg:
                if not reg_email or not reg_password:
                    st.warning("Lütfen E-posta ve Şifre alanlarını doldurun.")
                elif not chk_kendim and not chk_isim:
                    st.warning("Lütfen en az bir kullanım amacı seçin.")
                else:
                    purposes = []
                    if chk_kendim: purposes.append("Kendim için")
                    if chk_isim: purposes.append("İşim için")
                    
                    try:
                        res = supabase.auth.sign_up({
                            "email": reg_email,
                            "password": reg_password,
                            "options": {
                                "data": {
                                    "phone": reg_phone,
                                    "purpose": ",".join(purposes)
                                }
                            }
                        })
                        if res.user:
                            st.success("Hesabınız oluşturuldu! Lütfen Giriş Yap sekmesinden giriş yapın.")
                    except Exception as e:
                        st.error(f"Kayıt Hatası: {str(e)}")

# ==========================================
# ➕ KART EKLEME MODALI (DIALOG)
# ==========================================
@st.dialog("🏷️ Yeni Görev Ekle")
def add_card_dialog(user_id, project_id, current_category):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    end_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")

    title = st.text_input("Görev Başlığı (*)", placeholder="Örn: Raporu tamamla")
    desc = st.text_area("Açıklama", placeholder="Görev detaylarını buraya yazın...")
    
    col1, col2 = st.columns(2)
    with col1:
        start = st.text_input("Başlama Zamanı", value=now_str)
    with col2:
        end = st.text_input("Bitiş/Teslim Zamanı", value=end_str)

    priority = st.selectbox("Öncelik Seviyesi", ["Normal 🟡", "Düşük 🟢", "Yüksek 🔴"])
    tags = st.text_input("Etiketler (Virgülle ayırın)", placeholder="Örn: İş, Acil, Tasarım")

    if st.button("Kaydet", type="primary", use_container_width=True):
        if not title:
            st.error("Lütfen bir başlık girin!")
        else:
            supabase.table("cards").insert({
                "user_id": user_id,
                "project_id": project_id,
                "category": current_category,
                "title": title,
                "description": desc,
                "start_time": start,
                "end_time": end,
                "priority": priority,
                "tags": tags
            }).execute()
            st.rerun()

# ==========================================
# 🖥️ ANA UYGULAMA EKRANI
# ==========================================
def render_main_app(session):
    user_id = session.user.id
    user_email = session.user.email

    # Varsayılan Proje Kontrolü
    try:
        res = supabase.table("projects").select("id").eq("user_id", user_id).execute()
        if not res.data:
            supabase.table("projects").insert({
                "user_id": user_id,
                "name": "Kişisel İşlerim",
                "position": 0
            }).execute()
    except Exception as e:
        st.error(f"Varsayılan proje oluşturma hatası: {e}")

    # --- SOL SIDEBAR ---
    with st.sidebar:
        st.header("📝 JOTSY CLOUD")
        st.caption(f"👤 {user_email}")
        
        if st.button("🚪 Çıkış Yap", type="secondary", use_container_width=True):
            try:
                supabase.auth.sign_out()
            except:
                pass
            st.session_state["user_session"] = None
            st.rerun()

        st.divider()

        # Projelerim Bölümü
        st.subheader("📁 Projelerim")
        
        proj_res = supabase.table("projects").select("*").eq("user_id", user_id).order("position", desc=False).execute()
        projects = proj_res.data if proj_res.data else []

        proj_options = {p['name']: p['id'] for p in projects}
        selected_proj_name = st.selectbox("Proje Seçin:", list(proj_options.keys())) if proj_options else None
        selected_proj_id = proj_options[selected_proj_name] if selected_proj_name else None

        # Yeni Proje Ekleme
        with st.popover("+ Yeni Proje Oluştur"):
            new_proj_name = st.text_input("Proje Adı:")
            if st.button("Oluştur"):
                if new_proj_name:
                    last_pos = projects[-1]['position'] + 1 if projects else 0
                    supabase.table("projects").insert({
                        "user_id": user_id,
                        "name": new_proj_name,
                        "position": last_pos
                    }).execute()
                    st.rerun()

        st.divider()

        # Kategoriler Bölümü
        st.subheader("📌 Kategoriler")
        category_options = {
            "🎯 Yapılacaklar": "Yapılacaklar",
            "⚡ Devam Edenler": "Devam Edenler",
            "✅ Tamamlananlar": "Tamamlananlar"
        }
        selected_cat_label = st.radio("Kategori Seçin:", list(category_options.keys()))
        selected_category = category_options[selected_cat_label]

    # --- ANA İÇERİK ALANI ---
    col_title, col_search = st.columns([2, 1])
    
    with col_title:
        st.title(f"📁 {selected_proj_name or 'Proje'} ➔ {selected_category}")
    
    with col_search:
        search_query = st.text_input("🔍 Ara...", placeholder="Görev ara ve Enter'a bas")

    col_btn, _ = st.columns([1, 3])
    with col_btn:
        if st.button("🏷️ + Yeni Kart Ekle", type="primary", use_container_width=True):
            if selected_proj_id:
                add_card_dialog(user_id, selected_proj_id, selected_category)

    st.divider()

    # --- KARTLARI LİSTELEME ---
    if selected_proj_id:
        if search_query.strip():
            cards_res = supabase.table("cards").select("*").eq("project_id", selected_proj_id).execute()
            cards = [c for c in cards_res.data if matches_query(search_query, c.get('title'), c.get('description'), c.get('category'), c.get('priority'), c.get('tags'))]
        else:
            cards_res = supabase.table("cards").select("*").eq("project_id", selected_proj_id).eq("category", selected_category).execute()
            cards = cards_res.data

        if not cards:
            st.info("Bu alanda henüz bir görev bulunmuyor.")

        for card in cards:
            with st.container(border=True):
                c_head, c_del = st.columns([5, 1])
                with c_head:
                    st.markdown(f"### {card['title']}")
                with c_del:
                    if st.button("🗑️", key=f"del_{card['id']}", help="Karta sil"):
                        supabase.table("cards").delete().eq("id", card['id']).execute()
                        st.rerun()

                if card.get('description'):
                    st.write(card['description'])

                st.caption(f"🟢 Başlangıç: {card.get('start_time')}  |  🏁 Bitiş: {card.get('end_time')}")
                st.caption(f"Öncelik: {card.get('priority')}  |  🏷️ Etiketler: {card.get('tags') or 'Yok'}")

                # Taşıma Butonları
                btn_cols = st.columns(4)
                cat = card['category']

                if cat == "Yapılacaklar":
                    if btn_cols[0].button("Devam Edenler'e Taşı 🚀", key=f"to_prog_{card['id']}"):
                        supabase.table("cards").update({"category": "Devam Edenler"}).eq("id", card['id']).execute()
                        st.rerun()
                    if btn_cols[1].button("Tamamlananlar'a Taşı 🚀", key=f"to_done_{card['id']}"):
                        supabase.table("cards").update({"category": "Tamamlananlar"}).eq("id", card['id']).execute()
                        st.rerun()

                elif cat == "Devam Edenler":
                    if btn_cols[0].button("Tamamlananlar'a Taşı 🚀", key=f"to_done_{card['id']}"):
                        supabase.table("cards").update({"category": "Tamamlananlar"}).eq("id", card['id']).execute()
                        st.rerun()

                elif cat == "Tamamlananlar":
                    if btn_cols[0].button("Yapılacaklar'a Taşı 🚀", key=f"to_todo_{card['id']}"):
                        supabase.table("cards").update({"category": "Yapılacaklar"}).eq("id", card['id']).execute()
                        st.rerun()
                    if btn_cols[1].button("Devam Edenler'e Taşı 🚀", key=f"to_prog_{card['id']}"):
                        supabase.table("cards").update({"category": "Devam Edenler"}).eq("id", card['id']).execute()
                        st.rerun()

# ==========================================
# UYGULAMA BAŞLATICI
# ==========================================
if st.session_state["user_session"] is None:
    render_auth_screen()
else:
    render_main_app(st.session_state["user_session"])