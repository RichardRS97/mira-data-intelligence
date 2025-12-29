import time
import psycopg2
import sys
from playwright.sync_api import sync_playwright

# --- CONFIGURAÇÕES ---
DB_HOST =("DB_HOST", "localhost"), # Se não achar, usa localhost
DB_NAME =("DB_NAME", "mira_db"),
DB_USER =("DB_USER", "admin"),# Valor padrão seguro (ou genérico)
DB_PASS =("DB_PASS"),         # <--- OBRIGA a usar variável de ambiente

AMAZON_TAG = " " # ID DE AFILIADO AMAZON

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

def clean_price(price_str):
    if not price_str: return 0.0
    clean = price_str.replace("R$", "").replace("\xa0", "").strip()
    clean = clean.replace(".", "").replace(",", ".")
    try:
        return float(clean)
    except:
        return 0.0

def save_product(data):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    price = data['price']
    old_price = data['original_price']
    if old_price == 0: old_price = price
    
    discount = 0
    if old_price > price:
        discount = ((old_price - price) / old_price) * 100

    raw_url = data['url']
    if "?" in raw_url:
        final_link = f"{raw_url.split('?')[0]}?tag={AMAZON_TAG}"
    else:
        final_link = f"{raw_url}?tag={AMAZON_TAG}"

    try:
        # --- MUDANÇA AQUI: Busca pela coluna 'url' (existente) em vez de 'url_original' ---
        cursor.execute("SELECT id FROM products WHERE url = %s", (raw_url,))
        
        if cursor.fetchone():
            print(f"      🔄 Já existe: {data['title'][:15]}...")
        else:
            # --- MUDANÇA AQUI: Insere na coluna 'url' ---
            cursor.execute("""
                INSERT INTO products 
                (title, price, original_price, discount_percent, category, image_url, 
                 url, url_monetizada, seller, installments_text, free_shipping, created_at, last_updated)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
            """, (
                data['title'], price, old_price, discount, data['search_term'],
                data['image'], 
                raw_url,     # Vai para a coluna 'url'
                final_link,  # Vai para a coluna 'url_monetizada'
                "Amazon",
                data['installments'], data['free_shipping']
            ))
            conn.commit()
            print(f"      ✅ SALVO: R$ {price} | {data['title'][:20]}...")
            
    except Exception as e:
        print(f"      ❌ Erro SQL: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

def run_sniper(search_term):
    print(f"🎯 MIRA Spider V7 (Banco Original): '{search_term}'...")
    
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
        except:
            print("❌ Chrome fechado. Rode: chrome.exe --remote-debugging-port=9222")
            return

        context = browser.contexts[0]
        page = context.new_page()

        try:
            page.goto(f"https://www.amazon.com.br/s?k={search_term}", timeout=60000)
            page.wait_for_load_state("domcontentloaded")
            
            print("   📜 Rolando página...")
            for _ in range(3):
                page.mouse.wheel(0, 1000)
                time.sleep(1)

            products = page.locator('div[data-component-type="s-search-result"]')
            count = products.count()
            print(f"   🔍 Analisando {count} cards.")

            for i in range(count):
                try:
                    item = products.nth(i)
                    
                    # Título (V6 Logic)
                    title_el = item.locator("span.a-text-normal").first
                    if not title_el.is_visible(): title_el = item.locator("h2 span").first
                    if not title_el.is_visible(): continue
                    title = title_el.inner_text().strip()

                    # Link
                    link_el = item.locator("a.a-link-normal.s-underline-text").first
                    if not link_el.count(): link_el = item.locator("a.a-link-normal").first
                    if not link_el.count(): continue
                    full_url = f"https://www.amazon.com.br{link_el.get_attribute('href')}"

                    # Preço
                    price_final_str = None
                    price_container = item.locator(".a-price").first
                    if price_container.is_visible():
                        hidden_price = price_container.locator("span.a-offscreen").first
                        if hidden_price.count():
                            price_final_str = hidden_price.text_content()
                        else:
                            whole = price_container.locator(".a-price-whole").first.inner_text()
                            frac = price_container.locator(".a-price-fraction").first.inner_text()
                            price_final_str = f"{whole},{frac}"

                    if not price_final_str: continue

                    # Imagem e Extras
                    img_el = item.locator("img.s-image").first
                    image_url = img_el.get_attribute("src") if img_el.count() else None

                    installments_text = None
                    try:
                        texts = item.all_inner_texts()
                        for text in texts:
                             if "x de R$" in text:
                                 for line in text.split('\n'):
                                     if "x de R$" in line:
                                         installments_text = line.strip()
                                         break
                    except: pass

                    free_shipping = False
                    if item.locator("span[aria-label='Frete GRÁTIS']").count() > 0 or item.locator("i.a-icon-prime").count() > 0:
                        free_shipping = True

                    price_float = clean_price(price_final_str)
                    if price_float < 20: continue

                    save_product({
                        "title": title, "price": price_float, "original_price": price_float,
                        "url": full_url, "image": image_url, "search_term": search_term,
                        "installments": installments_text, "free_shipping": free_shipping
                    })

                except Exception: pass

        except Exception as e: print(f"❌ Erro Geral: {e}")
        print("🏁 Fim.")

if __name__ == "__main__":
    termo = "Monitor Gamer"
    if len(sys.argv) > 1: termo = " ".join(sys.argv[1:])
    run_sniper(termo)
