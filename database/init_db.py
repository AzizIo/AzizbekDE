import os
from pathlib import Path

import psycopg


class Database:
    """Работа с PostgreSQL для приложения «Мир мотоциклов»."""

    def __init__(self):
        self.conninfo = os.getenv("MOTO_DATABASE_URL", "dbname=moto_world")

    def connect(self):
        return psycopg.connect(self.conninfo)

    def create_tables(self):
        schema_path = Path(__file__).with_name("schema.sql")
        schema = schema_path.read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.execute(schema)

    def insert_data(self):
        users = [
            ("Алексей", "Иванов", "Сергеевич", "alex", "admin", "1234"),
            ("Иван", "Петров", "Андреевич", "ivan", "manager", "1234"),
            ("Пётр", "Сидоров", "Ильич", "petr", "client", "1234"),
            ("Анна", "Смирнова", "Олеговна", "anna", "client", "1234"),
        ]
        products = [
            (
                "Kawasaki Ninja 650", "Спортивные", "Kawasaki",
                "Двухцилиндровый двигатель, ABS",
                "Спортивно-туристический мотоцикл для города и трассы.",
                "assets/sport_bike.gif", 899000, 649, 4,
            ),
            (
                "Yamaha Tracer 7", "Туристические", "Yamaha",
                "Двухцилиндровый двигатель, ABS",
                "Универсальный туристический мотоцикл для дальних поездок.",
                "assets/touring_bike.gif", 1120000, 689, 3,
            ),
            (
                "Royal Enfield Classic 350", "Классические", "Royal Enfield",
                "Одноцилиндровый двигатель, воздушное охлаждение",
                "Классический мотоцикл с ретро-дизайном и комфортной посадкой.",
                "assets/classic_bike.gif", 525000, 349, 6,
            ),
            (
                "Urban Pro", "Экипировка", "MotoSafe",
                "Защитный шлем, ударопрочный корпус",
                "Мотоциклетный шлем для ежедневных поездок.",
                "assets/helmet.gif", 18900, 0, 12,
            ),
        ]
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM users")
                if cursor.fetchone()[0] == 0:
                    cursor.executemany(
                        """
                        INSERT INTO users
                            (first_name, last_name, patronymic, login, role, password)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        users,
                    )
                cursor.execute("SELECT COUNT(*) FROM products")
                if cursor.fetchone()[0] == 0:
                    cursor.executemany(
                        """
                        INSERT INTO products
                            (name, category, manufacturer, composition, description,
                             image_path, price, engine_volume, stock_quantity)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        products,
                    )

    def get_user_by_login(self, login):
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT id, first_name, last_name, patronymic, login, role, password
                FROM users WHERE login = %s
                """,
                (login,),
            ).fetchone()

    def get_categories(self):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT DISTINCT category FROM products ORDER BY category"
            ).fetchall()
        return [row[0] for row in rows]

    def get_filtered_catalog_products(
        self, search_text="", category="Все категории", sort_order="ASC"
    ):
        direction = "DESC" if str(sort_order).upper() == "DESC" else "ASC"
        pattern = f"%{search_text.strip()}%"
        query = f"""
            SELECT
                p.id, p.name, p.category, p.manufacturer, p.composition,
                p.description, p.image_path, p.price,
                CASE
                    WHEN NOT EXISTS (
                        SELECT 1
                        FROM order_items oi
                        JOIN orders o ON o.id = oi.order_id
                        WHERE oi.product_id = p.id
                          AND o.order_date >= date_trunc('month', CURRENT_DATE) - interval '1 month'
                          AND o.order_date < date_trunc('month', CURRENT_DATE)
                    )
                    THEN ROUND(p.price * 0.75, 2)
                    ELSE p.price
                END AS display_price,
                p.stock_quantity, p.engine_volume
            FROM products p
            WHERE (
                %s = '' OR p.name ILIKE %s OR p.description ILIKE %s
                OR p.manufacturer ILIKE %s
            )
            AND (%s = 'Все категории' OR p.category = %s)
            ORDER BY p.price {direction}, p.name
        """
        with self.connect() as connection:
            return connection.execute(
                query,
                (search_text.strip(), pattern, pattern, pattern, category, category),
            ).fetchall()

    def get_product_by_id(self, product_id):
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT id, name, category, manufacturer, composition, description,
                       image_path, price, stock_quantity, engine_volume
                FROM products WHERE id = %s
                """,
                (product_id,),
            ).fetchone()

    def get_product_by_name(self, name):
        pattern = f"%{name.strip()}%"
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT id, name, category, manufacturer, price, stock_quantity
                FROM products
                WHERE name ILIKE %s AND stock_quantity > 0
                ORDER BY name
                """,
                (pattern,),
            ).fetchall()

    def create_order(self, products, client_id):
        if not products:
            raise ValueError("Корзина пуста.")
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO orders (client_id, order_date, status)
                    VALUES (%s, CURRENT_DATE, 'Оформлен')
                    RETURNING id
                    """,
                    (client_id,),
                )
                order_id = cursor.fetchone()[0]
                for product_id, quantity in products:
                    quantity = int(quantity)
                    if quantity <= 0:
                        raise ValueError("Количество должно быть больше нуля.")
                    cursor.execute(
                        """
                        UPDATE products
                        SET stock_quantity = stock_quantity - %s
                        WHERE id = %s AND stock_quantity >= %s
                        RETURNING price
                        """,
                        (quantity, product_id, quantity),
                    )
                    row = cursor.fetchone()
                    if row is None:
                        raise ValueError(
                            f"Недостаточно товара на складе (ID {product_id})."
                        )
                    cursor.execute(
                        """
                        INSERT INTO order_items
                            (order_id, product_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (order_id, product_id, quantity, row[0]),
                    )
        return order_id

    def get_orders_by_client(self, client_id):
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT id, order_date, status
                FROM orders
                WHERE client_id = %s
                ORDER BY order_date DESC, id DESC
                """,
                (client_id,),
            ).fetchall()

    def get_all_orders(self):
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT o.id, u.first_name, u.last_name, u.patronymic,
                       o.status, o.order_date
                FROM orders o
                JOIN users u ON u.id = o.client_id
                ORDER BY o.order_date DESC, o.id DESC
                """
            ).fetchall()

    def get_order_items(self, order_id):
        with self.connect() as connection:
            return connection.execute(
                """
                SELECT oi.id, p.name, p.manufacturer, oi.quantity, oi.unit_price
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = %s
                ORDER BY oi.id
                """,
                (order_id,),
            ).fetchall()

    def add_product_to_order(self, order_id, product_id, quantity):
        quantity = int(quantity)
        if quantity <= 0:
            raise ValueError("Количество должно быть больше нуля.")
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE products
                    SET stock_quantity = stock_quantity - %s
                    WHERE id = %s AND stock_quantity >= %s
                    RETURNING price
                    """,
                    (quantity, product_id, quantity),
                )
                row = cursor.fetchone()
                if row is None:
                    raise ValueError("Недостаточно товара на складе.")
                cursor.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (order_id, product_id, quantity, row[0]),
                )

    def delete_order_item(self, item_id):
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT product_id, quantity FROM order_items WHERE id = %s",
                    (item_id,),
                )
                row = cursor.fetchone()
                if row is None:
                    raise ValueError("Позиция заказа не найдена.")
                product_id, quantity = row
                cursor.execute(
                    "UPDATE products SET stock_quantity = stock_quantity + %s WHERE id = %s",
                    (quantity, product_id),
                )
                cursor.execute("DELETE FROM order_items WHERE id = %s", (item_id,))

    def update_order_date(self, order_id, new_date):
        with self.connect() as connection:
            connection.execute(
                "UPDATE orders SET order_date = %s WHERE id = %s",
                (new_date, order_id),
            )

    def add_product(
        self, name, category, manufacturer, composition, description,
        price, engine_volume, stock_quantity, image_path
    ):
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO products
                    (name, category, manufacturer, composition, description,
                     price, engine_volume, stock_quantity, image_path)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    name, category, manufacturer, composition, description,
                    price, engine_volume, stock_quantity, image_path,
                ),
            )

    def delete_product(self, product_id):
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT COUNT(*) FROM order_items WHERE product_id = %s",
                    (product_id,),
                )
                if cursor.fetchone()[0]:
                    raise ValueError("Нельзя удалить товар, который есть в заказах.")
                cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
