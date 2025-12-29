import os
import io
import sys
import requests
import textwrap
import psycopg2
import random
from PIL import Image, ImageDraw, ImageFont, ImageChops

# --- CONFIGURAÇÕES ---
DB_HOST =("DB_HOST", "localhost"), # Se não achar, usa localhost
DB_NAME =("DB_NAME", "mira_db"),
DB_USER =("DB_USER", "admin"),# Valor padrão seguro (ou genérico)
DB_PASS =("DB_PASS"),         # <--- OBRIGA a usar variável de ambiente

# Cores do Tema MIRA (All Black / Neon)
COLOR_BG = "#0E1117"     
COLOR_TEXT = "#FFFFFF"   
COLOR_ACCENT = "#39FF14" 
COLOR_META = "#888888"   

OUTPUT_DIR = "posts_gerados"
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

def download_image(url):
    if not url: return None
    try:
        headers = {'User-Agent': 'Mozilla/5.0'} 
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return Image.open(io.BytesIO(response.content))
    except Exception as e:
        print(f"Erro download imagem: {e}")
        return None
    return None

def draw_rounded_rect(draw, box, radius, fill):
    x, y, w, h = box
    draw.rounded_rectangle((x, y, x + w, y + h), radius=radius, fill=fill)

def trim_whitespace(img):
    try:
        bg = Image.new(img.mode, img.size, img.getpixel((0,0)))
        diff = ImageChops.difference(img, bg)
        diff = ImageChops.add(diff, diff, 2.0, -100)
        bbox = diff.getbbox()
        if bbox:
            left, upper, right, lower = bbox
            return img.crop((max(0, left-10), max(0, upper-10), min(img.width, right+10), min(img.height, lower+10)))
    except:
        pass
    return img

# --- GERADOR DE LEGENDAS MULTIPLATAFORMA (V8 - Corrigido) ---
# Aceita apenas 2 argumentos agora (produto e nome do arquivo)
def generate_captions(product, filename_base):
    pid, title, price, original_price, discount, seller, img_url, affiliate_link, installments, free_shipping = product
    
    link_final = affiliate_link if affiliate_link else "[LINK EM BREVE]"
    
    frete_line = "🚚 FRETE GRÁTIS" if free_shipping else "📦 Consulte o frete"
    if installments:
        clean_installments = " ".join(installments.split())
        pagamento_line = f"💳 {clean_installments}"
        if "sem juros" in clean_installments.lower(): pagamento_line += " (Show!)"
    else:
        pagamento_line = "💳 Parcelamento disponível"

    # --- 1. INSTAGRAM ---
    caption_insta = f"""🔥 {title}

📉 De: R$ {original_price:,.2f}
🚀 POR: R$ {price:,.2f}

{pagamento_line}
{frete_line}

💎 Oportunidade High-Ticket.

🔗 LINK NA BIO (@ofertasmira)
Comente "EU QUERO" para receber o link!

#miraenterprise #oferta #hightech #achadinhos #promo
"""

    # --- 2. WHATSAPP ---
    caption_whats = f"""*🔥 ACHADO MIRA OFERTAS*

*{title}*

📉 De: ~R$ {original_price:,.2f}~
*🚀 POR: R$ {price:,.2f}*
_(Economia de {int(discount)}%)_

{pagamento_line}
{frete_line}

✅ *Compra Segura via Mercado Livre*
💎 *Vendedor:* {seller if seller else "Mercado Livre"}

🛒 *GARANTA AQUI:* {link_final}
"""

    # --- 3. X (TWITTER) ---
    caption_x = f"""🔥 {title[:50]}...

💰 R$ {price:,.2f}
📉 -{int(discount)}% OFF

{pagamento_line}

🛒 Link: {link_final}

#oferta #promoção #tech
"""

    # --- 4. TIKTOK ---
    caption_tiktok = f"""Vocês viram esse preço? 😱
{title} baixou muito!

De R$ {original_price:,.2f} por APENAS R$ {price:,.2f} 🔥
{pagamento_line}

Corre no link da bio pra garantir antes que acabe! 🏃‍♂️💨

#achadinhos #compras #mercadolivre #tech #fyp
"""

    # Salva TXT
    txt_filename = f"{filename_base}.txt"
    with open(txt_filename, "w", encoding="utf-8") as f:
        f.write("="*10 + " 📸 INSTAGRAM " + "="*10 + "\n")
        f.write(caption_insta)
        f.write("\n" + "="*10 + " 💬 WHATSAPP " + "="*10 + "\n")
        f.write(caption_whats)
        f.write("\n" + "="*10 + " 🐦 X (TWITTER) " + "="*10 + "\n")
        f.write(caption_x)
        f.write("\n" + "="*10 + " 🎵 TIKTOK " + "="*10 + "\n")
        f.write(caption_tiktok)
    
    print(f"   📝 Legendas salvas: {txt_filename}")

# --- GERADOR DE IMAGEM ---
def generate_post(product):
    pid, title, price, original_price, discount, seller, img_url, url_monetizada, installments, free_shipping = product
    
    if not img_url: return

    print(f"🎨 Renderizando: {title[:30]}...")

    img = Image.new('RGB', (1080, 1080), color=COLOR_BG)
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("arial.ttf", 55)
        font_price_big = ImageFont.truetype("arial.ttf", 110)
        font_price_old = ImageFont.truetype("arial.ttf", 45)
        font_badge = ImageFont.truetype("arial.ttf", 50)
    except:
        font_title = ImageFont.load_default()
        font_price_big = ImageFont.load_default()
        font_price_old = ImageFont.load_default()
        font_badge = ImageFont.load_default()

    # IMAGEM (Trim + Resize Force)
    product_img = download_image(img_url)
    if product_img:
        product_img = trim_whitespace(product_img)
        orig_w, orig_h = product_img.size
        ratio = orig_h / orig_w
        
        target_w = 1000          
        target_h_max = 550 

        new_w = target_w
        new_h = int(new_w * ratio)

        if new_h > target_h_max:
            new_h = target_h_max
            new_w = int(new_h / ratio)

        product_img = product_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        
        x_pos = (1080 - new_w) // 2
        y_pos = 230
        
        border_thickness = 4
        draw.rectangle(
            (x_pos - border_thickness, y_pos - border_thickness, 
             x_pos + new_w + border_thickness, y_pos + new_h + border_thickness), 
            fill=COLOR_ACCENT 
        )
        img.paste(product_img, (x_pos, y_pos))

    # Badge
    if discount and discount > 0:
        badge_text = f"-{int(discount)}% OFF"
        draw_rounded_rect(draw, (800, 190, 240, 70), 20, fill=COLOR_ACCENT)
        draw.text((825, 200), badge_text, font=font_badge, fill="#000000")

    # Título
    wrapper = textwrap.TextWrapper(width=34) 
    title_lines = wrapper.wrap(text=title)
    y_text = 40
    for line in title_lines[:2]: 
        text_w = draw.textlength(line, font=font_title)
        draw.text(((1080 - text_w) / 2, y_text), line, font=font_title, fill=COLOR_TEXT)
        y_text += 65

    draw.line((80, 880, 1000, 880), fill="#333333", width=2)

    # Preço
    if original_price and original_price > price:
        orig_text = f"De: R$ {original_price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        text_w = draw.textlength(orig_text, font=font_price_old)
        draw.text(((1080 - text_w) / 2, 910), orig_text, font=font_price_old, fill=COLOR_META)
        line_y = 910 + 22
        draw.line(((1080 - text_w) / 2 - 10, line_y, (1080 + text_w) / 2 + 10, line_y), fill=COLOR_META, width=3)

    price_text = f"R$ {price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    text_w = draw.textlength(price_text, font=font_price_big)
    draw.text(((1080 - text_w) / 2, 960), price_text, font=font_price_big, fill=COLOR_ACCENT)

    # Logo
    try:
        logo_path = "logo.png"
        if os.path.exists(logo_path):
            logo = Image.open(logo_path).convert("RGBA")
            logo.thumbnail((180, 90), Image.Resampling.LANCZOS)
            w_l, h_l = logo.size
            img.paste(logo, (1080 - w_l - 40, 1080 - h_l - 30), logo)
    except: pass

    # Salvar
    safe_title = "".join([c for c in title if c.isalnum() or c in (' ', '-', '_')]).rstrip()
    filename_base = f"{OUTPUT_DIR}/post_{pid}_{safe_title[:20]}"
    img.save(f"{filename_base}.png")
    
    # --- CORREÇÃO AQUI ---
    # Removido o argumento extra 'full_img_path'. Agora passa apenas 2 argumentos.
    generate_captions(product, filename_base)

def run():
    print("🏭 MIRA Content Factory V8.1 (Manual Social Hub)")
    conn = get_db_connection()
    cursor = conn.cursor()

    if len(sys.argv) < 2:
        print("\n🛑 Informe a Categoria ou Produto (ex: 'Smart TV')")
        return

    arg = sys.argv[1]
    base_select = """
        SELECT id, title, price, original_price, discount_percent, 
               seller, image_url, url_monetizada, installments_text, free_shipping 
        FROM products
    """

    if arg.isdigit():
        cursor.execute(f"{base_select} WHERE id = %s", (arg,))
        rows = cursor.fetchall()
    else:
        query = f"""
            {base_select} 
            WHERE (title ILIKE %s OR category ILIKE %s)
            AND price > 0 AND image_url IS NOT NULL 
            AND discount_percent > 5
            ORDER BY discount_percent DESC 
            LIMIT 30
        """
        cursor.execute(query, (f"%{arg}%", f"%{arg}%"))
        all_results = cursor.fetchall()

        if len(all_results) > 5:
            rows = random.sample(all_results, 5)
        else:
            rows = all_results

    if not rows:
        print("❌ Nada encontrado.")
        return

    print(f"🚀 Gerando {len(rows)} posts para '{arg}'...")
    for row in rows:
        try:
            generate_post(row)
        except Exception as e:
            print(f"❌ Erro: {e}")

    conn.close()

if __name__ == "__main__":
    run()
