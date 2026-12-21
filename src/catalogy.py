from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from database.init_db import Database


BG = "#101820"
PANEL = "#1A2732"
CARD = "#223340"
ACCENT = "#F2A900"
TEXT = "#F4F6F8"
MUTED = "#B7C2CC"


class Window:
    def __init__(
        self, width=1000, height=700, title="Мир мотоциклов",
        resizable=(True, True), icon=None, parent=None,
        login_window=None, user_id=0, role="client"
    ):
        self.db = Database()
        self.user_id = user_id
        self.role = role
        self.login_window = login_window
        self.cart = []
        self.photos = []

        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title(title)
        self.root.geometry(f"{width}x{height}+120+80")
        self.root.minsize(900, 620)
        self.root.resizable(*resizable)
        self.root.configure(bg=BG)
        self.root.option_add("*Font", "Calibri 11")
        self.create_widgets()
        self.apply_filters()
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)

    @staticmethod
    def make_button(parent, text, command):
        return tk.Button(
            parent, text=text, command=command, bg=ACCENT, fg="#17212A",
            activebackground="#FFC233", relief="flat",
            font=("Calibri", 11, "bold"), padx=13, pady=7, cursor="hand2"
        )

    def create_widgets(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=24, pady=(18, 8))
        tk.Label(
            header, text="MOTO WORLD", bg=BG, fg=ACCENT,
            font=("Calibri", 25, "bold")
        ).pack(side="left")
        role_name = {
            "admin": "Администратор",
            "manager": "Менеджер",
            "client": "Клиент",
        }.get(self.role, self.role)
        tk.Label(
            header, text=f"Мир мотоциклов  •  {role_name}",
            bg=BG, fg=TEXT, font=("Calibri", 14)
        ).pack(side="left", padx=18)

        toolbar = tk.Frame(self.root, bg=PANEL)
        toolbar.pack(fill="x", padx=24, pady=10)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.apply_filters())
        tk.Entry(
            toolbar, textvariable=self.search_var, width=34,
            bg="#2D404E", fg=TEXT, insertbackground=TEXT, relief="flat"
        ).pack(side="left", padx=12, pady=12, ipady=7)

        self.category_box = ttk.Combobox(
            toolbar, state="readonly",
            values=["Все категории"] + self.db.get_categories(), width=24
        )
        self.category_box.current(0)
        self.category_box.pack(side="left", padx=8)
        self.category_box.bind("<<ComboboxSelected>>", lambda _e: self.apply_filters())

        self.sort_box = ttk.Combobox(
            toolbar, state="readonly",
            values=["По возрастанию цены", "По убыванию цены"], width=22
        )
        self.sort_box.current(0)
        self.sort_box.pack(side="left", padx=8)
        self.sort_box.bind("<<ComboboxSelected>>", lambda _e: self.apply_filters())

        self.products_frame = tk.Frame(self.root, bg=BG)
        self.products_frame.pack(fill="both", expand=True, padx=24, pady=8)
        columns = ("name", "category", "manufacturer", "engine", "price", "stock")
        self.products_tree = ttk.Treeview(
            self.products_frame, columns=columns, show="headings", height=16
        )
        headings = {
            "name": ("Модель", 250),
            "category": ("Категория", 145),
            "manufacturer": ("Производитель", 150),
            "engine": ("Объём, см³", 105),
            "price": ("Цена, ₽", 120),
            "stock": ("На складе, шт.", 110),
        }
        for key, (label, width) in headings.items():
            self.products_tree.heading(key, text=label)
            self.products_tree.column(key, width=width, anchor="w")
        self.products_tree.tag_configure("low", foreground="#D94B4B")
        self.products_tree.pack(fill="both", expand=True)
        self.products_tree.bind("<Double-1>", lambda _e: self.show_selected_product())

        self.actions = tk.Frame(self.root, bg=BG)
        self.actions.pack(fill="x", padx=24, pady=(4, 18))
        if self.role in ("admin", "manager"):
            self.make_button(
                self.actions, "Заказы", self.open_manager_orders
            ).pack(side="left", padx=5)
        if self.role == "admin":
            self.make_button(
                self.actions, "Добавить товар", self.add_product_dialog
            ).pack(side="left", padx=5)
            self.make_button(
                self.actions, "Удалить товар", self.delete_selected_product
            ).pack(side="left", padx=5)
        if self.role == "client":
            self.make_button(
                self.actions, "Добавить в корзину", self.add_selected_to_cart
            ).pack(side="left", padx=5)
            self.make_button(
                self.actions, "Корзина", self.open_cart_window
            ).pack(side="left", padx=5)
            self.make_button(
                self.actions, "Мои заказы", self.open_my_orders
            ).pack(side="left", padx=5)
        self.make_button(
            self.actions, "Обновить каталог", self.apply_filters
        ).pack(side="right", padx=5)

    def close_window(self):
        self.root.destroy()
        if self.login_window:
            self.login_window.root.deiconify()

    def apply_filters(self):
        category = self.category_box.get() or "Все категории"
        sort_order = "DESC" if self.sort_box.get() == "По убыванию цены" else "ASC"
        try:
            rows = self.db.get_filtered_catalog_products(
                self.search_var.get(), category, sort_order
            )
        except Exception as error:
            messagebox.showerror("Ошибка базы данных", str(error))
            return
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        self.photos.clear()
        for row in rows:
            product_id, name, category, maker = row[:4]
            engine, price, stock = row[10], row[8], row[9]
            tags = ("low",) if stock <= 3 else ()
            self.products_tree.insert(
                "", "end", iid=str(product_id),
                values=(
                    name, category, maker or "—",
                    engine if engine else "—",
                    f"{float(price):,.2f}".replace(",", " "),
                    stock,
                ),
                tags=tags,
            )

    def selected_product_id(self):
        selection = self.products_tree.selection()
        return int(selection[0]) if selection else None

    def show_selected_product(self):
        product_id = self.selected_product_id()
        if product_id is None:
            messagebox.showwarning("Каталог", "Сначала выберите мотоцикл.")
            return
        product = self.db.get_product_by_id(product_id)
        if not product:
            messagebox.showerror("Каталог", "Товар не найден.")
            return

        win = tk.Toplevel(self.root)
        win.title(product[1])
        win.geometry("620x560")
        win.configure(bg=BG)
        tk.Label(
            win, text=product[1], bg=BG, fg=ACCENT,
            font=("Calibri", 20, "bold")
        ).pack(pady=12)
        image_path = Path(product[6])
        if image_path.is_file():
            try:
                photo = tk.PhotoImage(file=str(image_path))
                photo = photo.subsample(max(1, photo.width() // 300),
                                        max(1, photo.height() // 190))
                self.photos.append(photo)
                tk.Label(win, image=photo, bg=BG).pack(pady=4)
            except tk.TclError:
                pass

        info = [
            f"Категория: {product[2]}",
            f"Производитель: {product[3] or 'не указан'}",
            f"Двигатель: {product[9]} см³" if product[9] else "Тип товара: экипировка",
            f"Описание: {product[5] or product[4] or '—'}",
            f"Цена: {float(product[7]):,.2f} ₽".replace(",", " "),
            f"В наличии: {product[8]} шт.",
        ]
        for line in info:
            tk.Label(
                win, text=line, bg=BG, fg=TEXT, wraplength=560,
                justify="left", font=("Calibri", 12)
            ).pack(anchor="w", padx=24, pady=4)
        if self.role == "client" and product[8] > 0:
            self.make_button(
                win, "Добавить в корзину",
                lambda: self.add_to_cart(product_id, win)
            ).pack(pady=12)

    def add_selected_to_cart(self):
        product_id = self.selected_product_id()
        if product_id is None:
            messagebox.showwarning("Корзина", "Выберите товар в каталоге.")
            return
        self.add_to_cart(product_id)

    def add_to_cart(self, product_id, detail_window=None):
        product = self.db.get_product_by_id(product_id)
        if not product or product[8] <= 0:
            messagebox.showwarning("Нет в наличии", "Товара сейчас нет на складе.")
            return
        quantity = simpledialog.askinteger(
            "Количество", f"{product[1]}\nДоступно: {product[8]} шт.",
            parent=self.root, minvalue=1, maxvalue=product[8]
        )
        if quantity is None:
            return
        for item in self.cart:
            if item[0] == product_id:
                if item[1] + quantity > product[8]:
                    messagebox.showwarning("Склад", "В корзине превышен остаток.")
                    return
                item[1] += quantity
                break
        else:
            self.cart.append([product_id, quantity, float(product[7]), product[1]])
        if detail_window:
            detail_window.destroy()
        messagebox.showinfo("Корзина", "Товар добавлен в корзину.")

    def open_cart_window(self):
        win = tk.Toplevel(self.root)
        win.title("Корзина")
        win.geometry("620x420")
        win.configure(bg=BG)
        tk.Label(
            win, text="Корзина покупателя", bg=BG, fg=ACCENT,
            font=("Calibri", 18, "bold")
        ).pack(pady=12)
        tree = ttk.Treeview(
            win, columns=("name", "qty", "price", "sum"),
            show="headings", height=10
        )
        for key, label, width in (
            ("name", "Товар", 250), ("qty", "Количество", 90),
            ("price", "Цена, ₽", 110), ("sum", "Сумма, ₽", 120)
        ):
            tree.heading(key, text=label)
            tree.column(key, width=width)
        tree.pack(fill="both", expand=True, padx=14, pady=8)
        total = 0
        for item in self.cart:
            amount = item[1] * item[2]
            total += amount
            tree.insert(
                "", "end", values=(
                    item[3], item[1], f"{item[2]:,.2f}".replace(",", " "),
                    f"{amount:,.2f}".replace(",", " "),
                )
            )
        tk.Label(
            win, text=f"Итого: {total:,.2f} ₽".replace(",", " "),
            bg=BG, fg=TEXT, font=("Calibri", 15, "bold")
        ).pack(pady=8)
        buttons = tk.Frame(win, bg=BG)
        buttons.pack(pady=10)
        self.make_button(
            buttons, "Оформить заказ", lambda: self.submit_order(win)
        ).pack(side="left", padx=6)
        self.make_button(
            buttons, "Очистить корзину",
            lambda: (self.cart.clear(), win.destroy())
        ).pack(side="left", padx=6)

    def submit_order(self, cart_window):
        if not self.cart:
            messagebox.showwarning("Корзина", "Корзина пуста.")
            return
        try:
            order_id = self.db.create_order(
                [(item[0], item[1]) for item in self.cart], self.user_id
            )
        except Exception as error:
            messagebox.showerror("Не удалось оформить заказ", str(error))
            return
        self.cart.clear()
        cart_window.destroy()
        self.apply_filters()
        messagebox.showinfo("Заказ оформлен", f"Номер вашего заказа: {order_id}")

    def open_my_orders(self):
        win = tk.Toplevel(self.root)
        win.title("Мои заказы")
        win.geometry("600x380")
        tree = ttk.Treeview(
            win, columns=("id", "date", "status"), show="headings"
        )
        for key, label, width in (
            ("id", "№ заказа", 100), ("date", "Дата", 180),
            ("status", "Статус", 200)
        ):
            tree.heading(key, text=label)
            tree.column(key, width=width)
        tree.pack(fill="both", expand=True, padx=12, pady=12)
        for order in self.db.get_orders_by_client(self.user_id):
            tree.insert("", "end", values=order)

        def details(_event=None):
            selected = tree.selection()
            if not selected:
                return
            order_id = int(tree.item(selected[0], "values")[0])
            self.show_order_items_message(order_id)

        tree.bind("<Double-1>", details)

    def show_order_items_message(self, order_id):
        rows = self.db.get_order_items(order_id)
        total = sum(row[3] * float(row[4]) for row in rows)
        lines = [
            f"{name} ({maker}) — {qty} шт. × {price:.2f} ₽"
            for _id, name, maker, qty, price in rows
        ]
        messagebox.showinfo(
            f"Заказ №{order_id}",
            "\n".join(lines) + f"\n\nИтого: {total:.2f} ₽"
        )

    def open_manager_orders(self):
        win = tk.Toplevel(self.root)
        win.title("Управление заказами — Moto World")
        win.geometry("850x480")
        tree = ttk.Treeview(
            win, columns=("id", "client", "date", "status"),
            show="headings"
        )
        for key, label, width in (
            ("id", "№", 70), ("client", "Клиент", 300),
            ("date", "Дата", 180), ("status", "Статус", 180)
        ):
            tree.heading(key, text=label)
            tree.column(key, width=width)
        tree.pack(fill="both", expand=True, padx=12, pady=12)

        def refresh():
            for node in tree.get_children():
                tree.delete(node)
            for order_id, first, last, patronymic, status, date in self.db.get_all_orders():
                tree.insert(
                    "", "end", values=(
                        order_id, f"{last} {first} {patronymic or ''}".strip(),
                        date, status
                    )
                )

        def open_details(_event=None):
            selection = tree.selection()
            if selection:
                order_id = int(tree.item(selection[0], "values")[0])
                self.show_order_details(order_id, refresh)

        tree.bind("<Double-1>", open_details)
        refresh()

    def show_order_details(self, order_id, refresh_orders):
        win = tk.Toplevel(self.root)
        win.title(f"Состав заказа №{order_id}")
        win.geometry("760x480")
        tree = ttk.Treeview(
            win, columns=("name", "maker", "qty", "price", "sum"),
            show="headings"
        )
        for key, label, width in (
            ("name", "Модель", 220), ("maker", "Производитель", 150),
            ("qty", "Количество", 90), ("price", "Цена за шт.", 110),
            ("sum", "Сумма", 110)
        ):
            tree.heading(key, text=label)
            tree.column(key, width=width)
        tree.pack(fill="both", expand=True, padx=12, pady=12)

        total_label = tk.Label(win, text="Итого: 0 ₽", font=("Calibri", 14, "bold"))
        total_label.pack(pady=5)

        def refresh():
            for node in tree.get_children():
                tree.delete(node)
            total = 0
            for item_id, name, maker, qty, price in self.db.get_order_items(order_id):
                amount = qty * float(price)
                total += amount
                tree.insert(
                    "", "end", iid=str(item_id),
                    values=(name, maker, qty, f"{float(price):.2f}", f"{amount:.2f}")
                )
            total_label.configure(text=f"Итого: {total:.2f} ₽")

        def add_item():
            query = simpledialog.askstring(
                "Поиск товара", "Введите название модели:", parent=win
            )
            if not query:
                return
            matches = self.db.get_product_by_name(query)
            if not matches:
                messagebox.showwarning("Поиск", "Подходящие товары не найдены.")
                return
            options = "\n".join(
                f"ID {row[0]} — {row[1]} ({row[2]}), {row[5]} шт."
                for row in matches
            )
            product_id = simpledialog.askinteger(
                "Выбор товара", options + "\n\nВведите ID товара:",
                parent=win
            )
            if product_id is None:
                return
            if product_id not in [row[0] for row in matches]:
                messagebox.showwarning("Выбор товара", "Такого ID нет в результатах поиска.")
                return
            quantity = simpledialog.askinteger(
                "Количество", "Сколько единиц добавить?", parent=win,
                minvalue=1
            )
            if quantity is None:
                return
            try:
                self.db.add_product_to_order(order_id, product_id, quantity)
                refresh()
                self.apply_filters()
                refresh_orders()
            except Exception as error:
                messagebox.showerror("Ошибка", str(error))

        def remove_item():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Заказ", "Выберите позицию для удаления.")
                return
            if not messagebox.askyesno("Подтверждение", "Удалить выбранную позицию?"):
                return
            try:
                self.db.delete_order_item(int(selected[0]))
                refresh()
                self.apply_filters()
                refresh_orders()
            except Exception as error:
                messagebox.showerror("Ошибка", str(error))

        buttons = tk.Frame(win)
        buttons.pack(pady=8)
        self.make_button(buttons, "Добавить позицию", add_item).pack(side="left", padx=5)
        self.make_button(buttons, "Удалить позицию", remove_item).pack(side="left", padx=5)
        if self.role == "admin":
            self.make_button(
                buttons, "Изменить дату", lambda: self.edit_order_date(order_id, refresh_orders)
            ).pack(side="left", padx=5)
        refresh()

    def edit_order_date(self, order_id, refresh_orders):
        value = simpledialog.askstring(
            "Дата заказа", "Введите новую дату в формате ГГГГ-ММ-ДД:",
            parent=self.root
        )
        if not value:
            return
        try:
            from datetime import date
            parsed = date.fromisoformat(value)
            self.db.update_order_date(order_id, parsed)
            refresh_orders()
        except ValueError:
            messagebox.showerror("Дата", "Введите корректную дату ГГГГ-ММ-ДД.")
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def add_product_dialog(self):
        fields = [
            ("Название модели", "name"),
            ("Категория", "category"),
            ("Производитель", "manufacturer"),
            ("Описание / характеристики", "description"),
            ("Цена", "price"),
            ("Объём двигателя, см³ (0 для экипировки)", "engine"),
            ("Количество на складе", "stock"),
            ("Путь к GIF/PNG в assets/", "image"),
        ]
        values = {}
        for label, key in fields:
            value = simpledialog.askstring("Новый товар", label, parent=self.root)
            if value is None:
                return
            values[key] = value.strip()
        try:
            self.db.add_product(
                values["name"], values["category"], values["manufacturer"],
                "", values["description"], float(values["price"]),
                int(values["engine"]), int(values["stock"]), values["image"]
            )
            self.category_box["values"] = ["Все категории"] + self.db.get_categories()
            self.apply_filters()
        except Exception as error:
            messagebox.showerror("Новый товар", str(error))

    def delete_selected_product(self):
        product_id = self.selected_product_id()
        if product_id is None:
            messagebox.showwarning("Каталог", "Сначала выберите товар.")
            return
        if not messagebox.askyesno("Удаление", "Удалить выбранный товар?"):
            return
        try:
            self.db.delete_product(product_id)
            self.apply_filters()
        except Exception as error:
            messagebox.showerror("Удаление", str(error))
