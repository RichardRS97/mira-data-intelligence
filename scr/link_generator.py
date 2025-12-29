import time
import psycopg2
import re
import random
import sys
from datetime import datetime
from playwright.sync_api import sync_playwright

# --- CONFIGURAÇÕES ---
DB_HOST =("DB_HOST", "localhost"), # Se não achar, usa localhost
DB_NAME =("DB_NAME", "mira_db"),
DB_USER =("DB_USER", "admin"),# Valor padrão seguro (ou genérico)
DB_PASS =("DB_PASS"),         # <--- OBRIGA a usar variável de ambiente


def get_db_connection():
    return psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)

def clean_price(text):
    if not text: return 0.0
    try:
        clean = re.sub(r'[^\d,]', '', text)
        clean = clean.replace(',', '.')
        return float(clean)
    except:
        return 0.0

def run():
    # --- LEITURA DO COMANDO ---
    if len(sys.argv) < 2:
        print("⚠️  ERRO: Escolha o modo!")
        print("   Use: python link_generator.py cadastrar  (Gera links novos)")
        print("   Use: python link_generator.py atualizar  (Monitora preços e dados ricos)")
        return

    mode = sys.argv[1].lower()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # --- SELEÇÃO DE PRODUTOS ---
    query = ""
    if mode == "cadastrar":
        print("🚀 MODO CADASTRAR: Buscando produtos sem Link...")
        query = """
            SELECT url, title, url_monetizada FROM products 
            WHERE (url_monetizada IS NULL OR url_monetizada = '')
            ORDER BY last_updated ASC NULLS FIRST LIMIT 1500
        """
    elif mode == "atualizar":
        print("🔄 MODO ATUALIZAR: Monitorando preços e preenchendo dados ricos...")
        # Prioriza quem não tem parcelamento preenchido ainda
        query = """
            SELECT url, title, url_monetizada FROM products 
            WHERE url_monetizada IS NOT NULL AND url_monetizada != ''
            ORDER BY 
                (installments_text IS NULL) DESC, 
                last_updated ASC NULLS FIRST 
            LIMIT 1500
        """
    else:
        print("❌ Modo inválido.")
        return

    cursor.execute(query)
    rows = cursor.fetchall()
    
    if not rows:
        print(f"✅ Nada para processar em '{mode}'.")
        return

    print(f"🕵️ Processando {len(rows)} itens...")

    try:
        with sync_playwright() as p:
            print("🔌 Conectando ao Chrome (Porta 9222)...")
            try:
                browser = p.chromium.connect_over_cdp("http://localhost:9222")
            except:
                print("❌ Chrome fechado. Rode: chrome.exe --remote-debugging-port=9222")
                return

            context = browser.contexts[0]
            
            # ATIVAÇÃO DO SNIPER: PERMISSÃO DE CLIPBOARD
            context.grant_permissions(['clipboard-read', 'clipboard-write'])
            
            page = context.pages[0] if context.pages else context.new_page()

            for row in rows:
                original_url = row[0]
                title_prod = row[1]
                existing_affiliate = row[2]
                
                print(f"\n🎯 Analisando: {title_prod[:30]}...")
                
                # Variáveis padrão
                current_price = 0.0
                original_price = 0.0
                discount = 0
                stars = 0.0
                commission = 0.0
                affiliate_link = existing_affiliate
                
                # Variáveis Ricas (Visual + Gatilhos)
                image_url = None
                seller_name = None
                installments_text = None
                free_shipping = False

                try:
                    page.goto(original_url)
                    page.wait_for_load_state("domcontentloaded")
                    time.sleep(1.5)

                    # --- 1. CAPTURA DE DADOS (PREÇO, IMAGEM, VENDEDOR) ---
                    try:
                        # Preço Atual
                        price_el = page.locator(".ui-pdp-price__second-line .andes-money-amount__fraction").first
                        if price_el.count(): current_price = clean_price(price_el.inner_text())

                        # Preço Original
                        old_el = page.locator(".ui-pdp-price__original-value .andes-money-amount__fraction").first
                        if not old_el.count(): old_el = page.locator("s .andes-money-amount__fraction").first
                        if old_el.count():
                            original_price = clean_price(old_el.inner_text())
                            if original_price > current_price:
                                discount = int(((original_price - current_price) / original_price) * 100)
                        else: original_price = current_price

                        # Estrelas
                        rating_el = page.query_selector(".ui-pdp-review__rating")
                        if not rating_el: rating_el = page.query_selector(".poly-reviews__rating")
                        if rating_el: stars = float(rating_el.inner_text().strip())

                        # Imagem
                        img_el = page.locator("figure.ui-pdp-gallery__figure img").first
                        if not img_el.count(): img_el = page.locator("img.ui-pdp-image").first
                        if img_el.count(): image_url = img_el.get_attribute("src")

                        # Vendedor
                        seller_el = page.locator("a.ui-pdp-seller__link-trigger").first
                        if not seller_el.count(): seller_el = page.locator("div.ui-pdp-seller__header__title").first
                        if seller_el.count(): seller_name = seller_el.inner_text().replace("Vendido por", "").strip()

                        # --- NOVA CAPTURA: GATILHOS (PARCELAMENTO E FRETE) ---
                        
                        # A) Parcelamento (Busca texto tipo "em 10x ...")
                        inst_el = page.locator(".ui-pdp-price__subtitles p").first
                        if not inst_el.count(): inst_el = page.locator("#pricing_subtitles p").first
                        if inst_el.count():
                            installments_text = inst_el.inner_text().strip()
                            # print(f"      💳 Parcelamento: {installments_text}")

                        # B) Frete
                        # Procura a área de frete e vê se tem a palavra "grátis"
                        shipping_el = page.locator(".ui-pdp-media__title").first
                        if not shipping_el.count(): shipping_el = page.locator(".ui-pdp-shipping__title").first
                        
                        if shipping_el.count():
                            frete_txt = shipping_el.inner_text().lower()
                            if "grátis" in frete_txt or "gratis" in frete_txt:
                                free_shipping = True
                                # print("      🚚 Frete Grátis: SIM")

                        # Comissão (Se visível na barra)
                        comm_el = page.locator("text=/GANHOS.*%/").first
                        if not comm_el.is_visible():
                            comm_el = page.locator("span:has-text('%'):near(button:has-text('Compartilhar'))").first
                        if comm_el.is_visible():
                            match_comm = re.search(r'(\d+)[%,]', comm_el.inner_text())
                            if match_comm: commission = float(match_comm.group(1))

                    except Exception as e: 
                        print(f"   ⚠️ Erro visual: {e}")

                    # --- 2. GERAÇÃO DE LINK (A LÓGICA SNIPER COMPLETA) ---
                    # Só tenta gerar se não tiver link ou se o link não for /sec/
                    if mode == "cadastrar" and (not existing_affiliate or "/sec/" not in str(existing_affiliate)):
                        print("     🔗 Iniciando Sniper Protocol...")
                        
                        # Scroll Hack para destravar JS
                        page.keyboard.press("PageDown"); time.sleep(0.5); page.keyboard.press("PageUp")
                        
                        share_btn = page.locator("button:has-text('Compartilhar')").first
                        if share_btn.is_visible():
                            share_btn.click()
                            time.sleep(1.5) # Espera modal

                            # TÁTICA 1: INPUT DIRETO
                            link_input = page.locator("div[role='dialog'] input[value*='mercadolivre.com/sec/']").first
                            if link_input.is_visible():
                                affiliate_link = link_input.get_attribute("value")
                                print(f"      💎 LINK (Input Direto): {affiliate_link}")
                            
                            # TÁTICA 2: CLIPBOARD HIJACK
                            else:
                                print("      🔫 Input oculto. Usando Clipboard Sniper...")
                                copy_btn = page.locator("div[role='dialog'] button[aria-label*='Copiar']").first
                                if not copy_btn.count():
                                    copy_btn = page.locator("div[role='dialog'] button:has(svg)").last
                                
                                if copy_btn.is_visible():
                                    copy_btn.click()
                                    time.sleep(0.5)
                                    raw_text = page.evaluate("navigator.clipboard.readText()")
                                    
                                    match = re.search(r'(https?://mercadolivre\.com/sec/[a-zA-Z0-9]+)', raw_text)
                                    if match:
                                        affiliate_link = match.group(1)
                                        print(f"      🎯 SNIPER SUCESSO: {affiliate_link}")
                                    else:
                                        print(f"      ⚠️ Falha no Regex: {raw_text[:20]}...")
                                else:
                                    print("      ❌ Botão copiar sumiu.")
                            
                            page.keyboard.press("Escape")
                        else:
                            print("     ❌ Botão Compartilhar sumiu.")

                except Exception as e:
                    print(f"⚠️ Erro na página: {e}")

                # --- 3. SALVAR NO BANCO (COM TODOS OS CAMPOS NOVOS) ---
                try:
                    if affiliate_link or current_price > 0:
                        cursor.execute("""
                            UPDATE products 
                            SET url_monetizada = %s, 
                                stars = %s, 
                                original_price = %s, 
                                discount_percent = %s, 
                                price = %s,
                                commission_percent = %s,
                                image_url = %s,
                                seller = %s,
                                installments_text = %s,
                                free_shipping = %s,
                                last_updated = NOW() 
                            WHERE url = %s
                        """, (
                            affiliate_link, stars, original_price, discount, current_price, 
                            commission, image_url, seller_name,
                            installments_text, free_shipping, # <--- CAMPOS NOVOS AQUI
                            original_url
                        ))
                        conn.commit()
                        
                        log_extra = ""
                        if installments_text: log_extra += " | 💳 Parcelas OK"
                        if free_shipping: log_extra += " | 🚚 Frete OK"
                        
                        print(f"   ✅ Salvo! R$ {current_price}{log_extra}")
                except Exception as e:
                    print(f"❌ Erro SQL: {e}")

                time.sleep(random.uniform(2, 4))

    except Exception as e:
        print(f"❌ Erro Geral Playwright: {e}")

    conn.close()
    print("🏁 Fim.")

if __name__ == "__main__":
    run()
