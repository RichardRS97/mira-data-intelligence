# importando as bibliotecas utilizadas

import streamlit as st 
import pandas as pd 
import psycopg2 
import plotly.express as px 
import os 
from PIL import Image 

# --- DETETIVE DE ARQUIVOS ---
pasta_atual = os.path.dirname(os.path.abspath(__file__))
# Nome exato do arquivo (logo)
nomes = ["mira_logo_black_bg.png", "logo.png", "logo.jpg"]
caminho_logo = next((os.path.join(pasta_atual, n) for n in nomes if os.path.exists(os.path.join(pasta_atual, n))), None)

page_icon_config = Image.open(caminho_logo) if caminho_logo else "💰"

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(
    layout="wide",
    page_title="MIRA System"
    page_icon=page_icon_config
)

# --- CSS HACK: MODO "ALL BLACK" ---
st.markdown("""
    <style>
        /* Fundo Principal Preto Absoluto */
        .stApp {
            background-color: #000000;
            }
            
            /* Fundo da Barra Lateral (Sidebar) Preto também (Opcional, se quiser cinza tire isso) */
            [data-testid="stsidebar"] {
                background-color: #050505; */ levemente diferente para contrate sutil */
            }
            
            /* Ajuste de texto para garantir contraste no preto */
            h1, h1, h3, p, div, span {
                color: #FFFFFF !important;
            
            }
            
            /* Ajuste das métricas */
            [data-testid+"stMetricValue"] {
                color: #39FF14 !important; /* Verde Neon Mira nos números*/
            
            }
            
            .block-container {padding-top: 1rem: padding_bottom: 0rem}
            div[data-testid="stColumnCofigProgress"] {
                aligment_baseline: middle;
            }
    </style>
""", unsafe_allow_html=True)

# --- CONEXÃO E DADOS ---
@st.cache_data(ttl=60, show_spinner="🔍 MIRA: Buscando oportunidades...")
def get_data_from_db():
    try:
        conn = psycopg2.connect(
            host="localhost", database="mira_db", user="admin", password="mira123"
        )
        query = """
            SELECT title, price, original_price, discount_percent, stars, category, 
                   url_monetizada, url, created_at, updated_at, commission_percent 
            FROM products 
            ORDER BY updated_at DESC, created_at DESC
        """
        df = pd.read_sql(query, conn)
        conn.close()
        
        if not df.empty:
            df['discount_percent'] = df['discount_percent'].fillna(0)
            df['commission_percent'] = df['commission_percent'].fillna(0)
            df['original_price'] = df['original_price'].fillna(df['price'])
            df['category'] = df['category'].fillna('Geral')
            df['updated_at'] = pd.to_datetime(df['updated_at']).fillna(pd.to_datetime(df['created_at']))
            df['lucro_estimado'] = df['price'] * (df['commission_percent'] / 100)
            
        return df
    except Exception as e:
        st.error(f"⚠️ Erro de Conexão: {e}")
        return pd.DataFrame()

df = get_data_from_db()

# --- SIDEBAR ---
st.sidebar.header("🎛️ Filtros MIRA")
if not df.empty:
    search = st.sidebar.text_input("🔍 Buscar Produto")
    cats = sorted(df['category'].unique().tolist())
    sel_cats = st.sidebar.multiselect("📂 Categoria", cats)
    status = st.sidebar.radio("🔗 Status do Link", ["Todos", "✅ Monetizados", "⚠️ Sem Link"])
    min_comm = st.sidebar.slider("💰 Comissão Mínima (%)", 0, 20, 0)
    
    if st.sidebar.button("🔄 Forçar Atualização"):
        st.cache_data.clear()
        st.rerun()

    df_f = df.copy()
    if search: df_f = df_f[df_f['title'].str.contains(search, case=False, na=False)]
    if sel_cats: df_f = df_f[df_f['category'].isin(sel_cats)]
    if status == "✅ Monetizados": df_f = df_f[df_f['url_monetizada'].notnull()]
    elif status == "⚠️ Sem Link": df_f = df_f[df_f['url_monetizada'].isnull()]
    if min_comm > 0: df_f = df_f[df_f['commission_percent'] >= min_comm]
else:
    st.sidebar.warning("Sem dados.")
    df_f = pd.DataFrame()

# --- LAYOUT PRINCIPAL ---

# Agora a mágica é simples: Preto no Preto.
c_logo, c_title = st.columns([2, 10]) 

with c_logo:
    if caminho_logo:
        # Sem truques de fundo. A imagem original preta vai fundir com o fundo preto do site.
        st.image(caminho_logo, use_container_width=True) 
    else:
        st.markdown("# 💰")

with c_title:
    st.markdown('<div style="margin-top: 20px;"></div>', unsafe_allow_html=True)
    st.title("MIRA System")
    st.markdown("**Monitoring Intelligence & Revenue Automation** | *Dashboard Operacional*")

st.divider()

if df_f.empty:
    st.info("Nenhum dado encontrado.")
else:
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("📦 Produtos", len(df_f))
    k2.metric("💵 Preço Médio", f"R$ {df_f['price'].mean():,.2f}")
    k3.metric("🤑 Lucro Potencial", f"R$ {df_f['lucro_estimado'].sum():,.2f}")
    max_comm = df_f['commission_percent'].max()
    top_prod = df_f.loc[df_f['commission_percent'].idxmax()]['title'][:15] + "..." if not df_f.empty else "-"
    k4.metric("🏆 Top Comissão", f"{max_comm:.1f}%", delta=top_prod)
    k5.metric("🔗 Links Prontos", df_f['url_monetizada'].notnull().sum())

    g1, g2 = st.columns([2, 1])
    with g1:
        # Gráfico com fundo preto e template dark
        fig = px.scatter(
            df_f, x="price", y="commission_percent", size="lucro_estimado", 
            color="category", title="💰 Mapa do Tesouro", hover_data=["title"], height=350
        )
        fig.update_layout(
            paper_bgcolor="#000000", # Fundo do gráfico preto
            plot_bgcolor="#000000",  # Fundo da área de plotagem preto
            font_color="white"       # Texto branco
        )
        st.plotly_chart(fig, use_container_width=True)
    with g2:
        df_lucro = df_f.groupby('category')['lucro_estimado'].mean().reset_index().sort_values('lucro_estimado')
        fig2 = px.bar(
            df_lucro, x='lucro_estimado', y='category', orientation='h', 
            title="📊 Lucro Médio", text_auto='.2s', height=350
        )
        fig2.update_traces(marker_color='#39FF14') # Barras Verde Neon
        fig2.update_layout(
            paper_bgcolor="#000000",
            plot_bgcolor="#000000",
            font_color="white"
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("📋 Painel de Oportunidades")
    st.dataframe(
        df_f,
        column_config={
            "title": st.column_config.TextColumn("Produto", width="large"),
            "category": st.column_config.TextColumn("Categoria"),
            "price": st.column_config.NumberColumn("Preço Atual", format="R$ %.2f"),
            "original_price": st.column_config.NumberColumn("Preço Original", format="R$ %.2f"),
            "discount_percent": st.column_config.ProgressColumn("Desconto", format="%d%%", min_value=0, max_value=100),
            "commission_percent": st.column_config.ProgressColumn("Comissão", format="%.1f%%", min_value=0, max_value=15),
            "lucro_estimado": st.column_config.NumberColumn("Lucro Est.", format="R$ %.2f"),
            "url_monetizada": st.column_config.LinkColumn("Link", display_text="🔗 Vender"),
            "url": st.column_config.LinkColumn("Origem", display_text="Ver Site"),
            "updated_at": st.column_config.DatetimeColumn("Última Ação", format="DD/MM HH:mm"),
            "stars": st.column_config.NumberColumn("Avaliação", format="%.1f ⭐")
        },
        hide_index=True, use_container_width=True, height=800
    )
