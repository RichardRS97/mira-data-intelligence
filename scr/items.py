# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy

class ProductItem(scrapy.Item):
    # --- Campos Padrão (Que já existiam) ---
    url = scrapy.Field()
    title = scrapy.Field()
    price_fraction = scrapy.Field()
    category = scrapy.Field()
    seller = scrapy.Field()
    stars = scrapy.Field()
    condition = scrapy.Field()
    review_count = scrapy.Field()
    source = scrapy.Field()
    
    # --- NOVOS CAMPOS (V6) - O ERRO ESTÁ AQUI ---
    # Se estas duas linhas não estiverem no arquivo, o erro vai continuar.
    installments_text = scrapy.Field() 
    free_shipping = scrapy.Field()
