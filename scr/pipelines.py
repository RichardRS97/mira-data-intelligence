import psycopg2
from itemadapter import ItemAdapter

class MiraCrawlerPipeline:
    def open_spider(self, spider):
        self.connection = psycopg2.connect(
            host="localhost", database="mira_db", user="admin", password="mira123"
        )
        self.cur = self.connection.cursor()

    def close_spider(self, spider):
        self.cur.close()
        self.connection.close()

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        # SQL de Inserção (UPSERT)
        insert_query = """
            INSERT INTO products (
                url, title, price, category, seller, stars, 
                installments_text, free_shipping, 
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (url) DO UPDATE SET
                price = EXCLUDED.price,
                title = EXCLUDED.title,
                seller = EXCLUDED.seller,
                stars = EXCLUDED.stars,
                installments_text = EXCLUDED.installments_text,
                free_shipping = EXCLUDED.free_shipping,
                updated_at = NOW();
        """
        
        try:
            self.cur.execute(insert_query, (
                adapter.get('url'), 
                adapter.get('title'), 
                adapter.get('price_fraction'), 
                adapter.get('category'), 
                adapter.get('seller'), 
                adapter.get('stars'), 
                adapter.get('installments_text'), # Campo Novo
                adapter.get('free_shipping')      # Campo Novo
            ))
            self.connection.commit()
        except Exception as e:
            print(f"❌ Erro SQL: {e}")
            self.connection.rollback()

        return item
