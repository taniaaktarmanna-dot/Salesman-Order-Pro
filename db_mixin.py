import flet as ft
import os
import csv
import json
import shutil
import sqlite3
import calendar
from datetime import datetime


class DatabaseMixin:
    def get_db_path(self):
        storage_dir = os.getenv("FLET_APP_STORAGE_DATA")
        if storage_dir:
            try:
                os.makedirs(storage_dir, exist_ok=True)
                return os.path.join(storage_dir, "easyorder.db")
            except Exception:
                pass
        return "easyorder.db"

    def get_backup_dir(self):
        b_dir = "/storage/emulated/0/Download/EasyOrder_Backup"
        try:
            os.makedirs(b_dir, exist_ok=True)
            return b_dir
        except Exception:
            return self.get_private_backup_dir()

    def get_private_backup_dir(self):
        p_dir = os.path.join(os.getenv("FLET_APP_STORAGE_DATA") or os.getcwd(), "EasyOrder_Backup")
        os.makedirs(p_dir, exist_ok=True)
        return p_dir

    def get_setting(self, key, default_val):
        try:
            self.cursor.execute("SELECT value FROM app_settings WHERE key=?", (key,))
            row = self.cursor.fetchone()
            return row[0] if row else default_val
        except Exception:
            return default_val

    def set_setting(self, key, val):
        self.cursor.execute(
            "INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)",
            (key, str(val)),
        )
        self.conn.commit()

    def get_login_required(self):
        return self.get_setting("login_required", "0") == "1"

    def set_login_required(self, required: bool):
        self.set_setting("login_required", "1" if required else "0")

    def get_monthly_total_target(self):
        cur_month = datetime.now().strftime("%Y-%m")
        saved_month = self.get_setting("monthly_target_month", "")
        if saved_month != cur_month:
            self.set_setting("monthly_target_month", cur_month)
            self.set_setting("monthly_total_target", "0")
            return 0.0
        try:
            return max(0.0, float(self.get_setting("monthly_total_target", "0")))
        except ValueError:
            return 0.0

    def set_monthly_total_target(self, amount: float):
        cur_month = datetime.now().strftime("%Y-%m")
        self.set_setting("monthly_target_month", cur_month)
        self.set_setting("monthly_total_target", str(max(0.0, amount)))

    def get_remaining_working_days(self):
        now_dt = datetime.now()
        _, last_day = calendar.monthrange(now_dt.year, now_dt.month)
        rem_days = 0
        for d in range(now_dt.day, last_day + 1):
            if datetime(now_dt.year, now_dt.month, d).weekday() != 4:
                rem_days += 1
        return max(1, rem_days)

    def refresh_memory_cache(self):
        try:
            self.cursor.execute("SELECT id, name, price, category, COALESCE(cost_price, 0) FROM products ORDER BY category, name")
            self.cached_products = self.cursor.fetchall()
            self.cursor.execute("SELECT id, name, phone, address, area FROM shops ORDER BY name")
            self.cached_shops = self.cursor.fetchall()
        except Exception:
            pass
    def init_db(self):
        self.conn = sqlite3.connect(self.get_db_path(), check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA journal_mode=WAL")
        self.cursor.execute("PRAGMA synchronous=NORMAL")

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        self.cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('login_required', '0')")
        self.cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('monthly_total_target', '0')")
        self.cursor.execute(
            "INSERT OR IGNORE INTO app_settings (key, value) VALUES ('monthly_target_month', ?)",
            (datetime.now().strftime("%Y-%m"),),
        )

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS admin_auth (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                password TEXT NOT NULL
            )
        """)
        self.cursor.execute("SELECT COUNT(*) FROM admin_auth")
        if self.cursor.fetchone()[0] == 0:
            self.cursor.execute(
                "INSERT INTO admin_auth (username, password) VALUES (?, ?)",
                ("admin", "1234"),
            )

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                category TEXT NOT NULL,
                cost_price REAL DEFAULT 0
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS shops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                phone TEXT,
                address TEXT,
                area TEXT
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop_name TEXT NOT NULL,
                shop_phone TEXT,
                shop_address TEXT,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                total_price REAL NOT NULL,
                order_date TEXT NOT NULL,
                discount REAL DEFAULT 0
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS delivered_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop_name TEXT NOT NULL,
                shop_phone TEXT,
                shop_address TEXT,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                total_price REAL NOT NULL,
                order_date TEXT NOT NULL,
                discount REAL DEFAULT 0
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS due_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop_name TEXT NOT NULL,
                shop_phone TEXT,
                entry_type TEXT NOT NULL,
                amount REAL NOT NULL,
                note TEXT,
                entry_date TEXT NOT NULL
            )
        """)
        self.conn.commit()
        self.cursor.execute("PRAGMA table_info(orders)")
        existing_cols = [col[1] for col in self.cursor.fetchall()]
        required_cols = {
            "shop_phone": "TEXT",
            "shop_address": "TEXT",
            "product_name": "TEXT",
            "quantity": "INTEGER",
            "total_price": "REAL",
            "order_date": "TEXT",
            "discount": "REAL DEFAULT 0",
        }
        for col_name, col_type in required_cols.items():
            if col_name not in existing_cols:
                self.cursor.execute(f"ALTER TABLE orders ADD COLUMN {col_name} {col_type}")

        self.cursor.execute("PRAGMA table_info(shops)")
        shop_cols = [col[1] for col in self.cursor.fetchall()]
        if "area" not in shop_cols:
            self.cursor.execute("ALTER TABLE shops ADD COLUMN area TEXT")

        self.cursor.execute("PRAGMA table_info(products)")
        prod_cols = [col[1] for col in self.cursor.fetchall()]
        if "cost_price" not in prod_cols:
            self.cursor.execute("ALTER TABLE products ADD COLUMN cost_price REAL DEFAULT 0")

        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_shop_date ON orders(shop_name, order_date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_deliv_date ON delivered_orders(order_date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_deliv_shop_date ON delivered_orders(shop_name, order_date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_cat ON products(category)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_due_shop ON due_ledger(shop_name)")
        self.conn.commit()

        self.cursor.execute("SELECT COUNT(*) FROM shops")
        if self.cursor.fetchone()[0] == 0:
            self.cursor.execute("SELECT DISTINCT shop_name, shop_phone, shop_address FROM orders")
            for sname, sphone, saddr in self.cursor.fetchall():
                if sname and sname.strip():
                    self.cursor.execute(
                        "INSERT OR IGNORE INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)",
                        (sname.strip(), sphone or "", saddr or "", ""),
                    )
            self.conn.commit()

        self.cursor.execute("SELECT COUNT(*) FROM products")
        if self.cursor.fetchone()[0] == 0:
            sample_products = [
                ("Soybean Oil 5L", 820.0, "Edible Oil", 780.0),
                ("Soybean Oil 1L", 168.0, "Edible Oil", 158.0),
                ("Mustard Oil 500ml", 145.0, "Edible Oil", 132.0),
                ("Miniket Rice 25kg", 1750.0, "Rice & Grains", 1660.0),
                ("Chinigura Rice 1kg", 135.0, "Rice & Grains", 122.0),
                ("Red Lentils (Dal) 1kg", 130.0, "Rice & Grains", 118.0),
                ("Potato Chips 20g", 15.0, "Snacks", 12.0),
                ("Chocolate Biscuit", 30.0, "Snacks", 24.0),
                ("Mango Juice 250ml", 25.0, "Beverages", 20.0),
                ("Mineral Water 500ml", 20.0, "Beverages", 15.0),
            ]
            self.cursor.executemany(
                "INSERT INTO products (name, price, category, cost_price) VALUES (?, ?, ?, ?)",
                sample_products,
            )
            self.conn.commit()

        self.refresh_memory_cache()

    def _build_json_backup_payload(self):
        payload = {"app": "EasyOrder", "version": 2, "tables": {}}
        table_queries = {
            "shops": "SELECT name, COALESCE(phone,''), COALESCE(address,''), COALESCE(area,'') FROM shops",
            "products": "SELECT name, price, category, COALESCE(cost_price,0) FROM products",
            "orders": "SELECT shop_name, COALESCE(shop_phone,''), COALESCE(shop_address,''), product_name, quantity, total_price, order_date, COALESCE(discount,0) FROM orders",
            "delivered_orders": "SELECT shop_name, COALESCE(shop_phone,''), COALESCE(shop_address,''), product_name, quantity, total_price, order_date, COALESCE(discount,0) FROM delivered_orders",
            "due_ledger": "SELECT shop_name, COALESCE(shop_phone,''), entry_type, amount, COALESCE(note,''), entry_date FROM due_ledger",
            "app_settings": "SELECT key, value FROM app_settings",
        }
        for tbl, sql in table_queries.items():
            self.cursor.execute(sql)
            payload["tables"][tbl] = [list(r) for r in self.cursor.fetchall()]
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    def _apply_json_restore_payload(self, raw_text):
        data = json.loads(raw_text.strip())
        if not isinstance(data, dict) or data.get("app") != "EasyOrder" or "tables" not in data:
            raise ValueError("Invalid EasyOrder backup data!")
        tables = data["tables"]
        self.cursor.execute("DELETE FROM shops")
        self.cursor.execute("DELETE FROM products")
        self.cursor.execute("DELETE FROM orders")
        self.cursor.execute("DELETE FROM delivered_orders")
        self.cursor.execute("DELETE FROM due_ledger")

        if tables.get("shops"):
            self.cursor.executemany(
                "INSERT OR IGNORE INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)",
                tables["shops"],
            )
        if tables.get("products"):
            norm_prods = []
            for p in tables["products"]:
                if len(p) >= 4:
                    norm_prods.append((p[0], p[1], p[2], p[3]))
                elif len(p) == 3:
                    norm_prods.append((p[0], p[1], p[2], 0.0))
            self.cursor.executemany(
                "INSERT INTO products (name, price, category, cost_price) VALUES (?, ?, ?, ?)",
                norm_prods,
            )
        if tables.get("orders"):
            self.cursor.executemany(
                "INSERT INTO orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                tables["orders"],
            )
        if tables.get("delivered_orders"):
            self.cursor.executemany(
                "INSERT INTO delivered_orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                tables["delivered_orders"],
            )
        if tables.get("due_ledger"):
            self.cursor.executemany(
                "INSERT INTO due_ledger (shop_name, shop_phone, entry_type, amount, note, entry_date) VALUES (?, ?, ?, ?, ?, ?)",
                tables["due_ledger"],
            )
        for k, v in tables.get("app_settings", []):
            self.cursor.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)", (k, str(v)))
        self.conn.commit()
        self.refresh_memory_cache()

    def export_full_offline_backup(self, ev=None):
        backup_dir = self.get_backup_dir()
        private_dir = self.get_private_backup_dir()
        try:
            self.conn.commit()
            json_blob = self._build_json_backup_payload()
            for target_dir in {backup_dir, private_dir}:
                try:
                    with open(os.path.join(target_dir, "EasyOrder_Full_Restore.txt"), "w", encoding="utf-8") as jf:
                        jf.write(json_blob)
                except Exception:
                    pass

            db_src = self.get_db_path()
            if os.path.exists(db_src):
                for target_dir in {backup_dir, private_dir}:
                    try:
                        shutil.copy2(db_src, os.path.join(target_dir, "easyorder_backup.db"))
                    except Exception:
                        pass

            exports = [
                ("All_Shops_Backup.csv", ["Shop Name", "Phone", "Area", "Address"], "SELECT name, COALESCE(phone,''), COALESCE(area,''), COALESCE(address,'') FROM shops ORDER BY name"),
                ("All_Products_Backup.csv", ["Product Name", "Category", "Price", "Cost Price"], "SELECT name, category, price, COALESCE(cost_price,0) FROM products ORDER BY category, name"),
                ("All_Delivered_Sales_Backup.csv", ["Date", "Shop Name", "Phone", "Address", "Product", "Qty", "Total Price", "Discount"], "SELECT order_date, shop_name, COALESCE(shop_phone,''), COALESCE(shop_address,''), product_name, quantity, total_price, COALESCE(discount,0) FROM delivered_orders ORDER BY order_date DESC, shop_name"),
                ("All_Orders_Backup.csv", ["Date", "Shop Name", "Phone", "Address", "Product", "Qty", "Total Price", "Discount"], "SELECT order_date, shop_name, COALESCE(shop_phone,''), COALESCE(shop_address,''), product_name, quantity, total_price, COALESCE(discount,0) FROM orders ORDER BY order_date DESC, shop_name"),
                ("All_Due_Khata_Backup.csv", ["Date", "Shop Name", "Phone", "Type", "Amount", "Note"], "SELECT entry_date, shop_name, COALESCE(shop_phone,''), entry_type, amount, COALESCE(note,'') FROM due_ledger ORDER BY id DESC"),
            ]
            for fname, headers, sql in exports:
                self.cursor.execute(sql)
                rows = self.cursor.fetchall()
                for target_dir in {backup_dir, private_dir}:
                    try:
                        with open(os.path.join(target_dir, fname), "w", newline="", encoding="utf-8-sig") as f:
                            writer = csv.writer(f)
                            writer.writerow(headers)
                            writer.writerows(rows)
                    except Exception:
                        pass

            self.show_info_dialog("Backup Complete ✓", "সব দোকান, পণ্য, সেলস ও বাকি খাতার Excel (CSV), ডাটাবেস ও EasyOrder_Full_Restore.txt সেভ হয়েছে:\n\nDownload/EasyOrder_Backup")
        except Exception as ex:
            self.show_snack(f"Backup failed: {ex}", is_error=True)

    def _restore_from_csv_folder(self, folder_path):
        files = ["All_Shops_Backup.csv", "All_Products_Backup.csv", "All_Delivered_Sales_Backup.csv", "All_Orders_Backup.csv", "All_Due_Khata_Backup.csv"]
        paths = [os.path.join(folder_path, fn) for fn in files]
        if not any(os.path.exists(p) for p in paths):
            return False

        def read_rows(p):
            if not os.path.exists(p):
                return []
            with open(p, "r", encoding="utf-8-sig") as f:
                rd = csv.reader(f)
                next(rd, None)
                return list(rd)

        s_rows, p_rows, d_rows, o_rows, due_rows = [read_rows(p) for p in paths]
        for tbl in ("shops", "products", "orders", "delivered_orders", "due_ledger"):
            self.cursor.execute(f"DELETE FROM {tbl}")

        for r in s_rows:
            if len(r) >= 4 and r[0].strip():
                self.cursor.execute("INSERT OR IGNORE INTO shops (name, phone, area, address) VALUES (?, ?, ?, ?)", (r[0].strip(), r[1], r[2], r[3]))
        for r in p_rows:
            if len(r) >= 3 and r[0].strip():
                self.cursor.execute("INSERT INTO products (name, category, price, cost_price) VALUES (?, ?, ?, ?)", (r[0].strip(), r[1], float(r[2] or 0), float(r[3] or 0) if len(r) >= 4 else 0.0))
        for r in d_rows:
            if len(r) >= 8:
                self.cursor.execute("INSERT INTO delivered_orders (order_date, shop_name, shop_phone, shop_address, product_name, quantity, total_price, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (r[0], r[1], r[2], r[3], r[4], int(float(r[5] or 0)), float(r[6] or 0), float(r[7] or 0)))
        for r in o_rows:
            if len(r) >= 8:
                self.cursor.execute("INSERT INTO orders (order_date, shop_name, shop_phone, shop_address, product_name, quantity, total_price, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (r[0], r[1], r[2], r[3], r[4], int(float(r[5] or 0)), float(r[6] or 0), float(r[7] or 0)))
        for r in due_rows:
            if len(r) >= 6:
                self.cursor.execute("INSERT INTO due_ledger (entry_date, shop_name, shop_phone, entry_type, amount, note) VALUES (?, ?, ?, ?, ?, ?)", (r[0], r[1], r[2], r[3], float(r[4] or 0), r[5]))
        self.conn.commit()
        self.refresh_memory_cache()
        return True

    def _open_manual_paste_restore_dialog(self):
        paste_tf = ft.TextField(hint_text="Download/EasyOrder_Backup/EasyOrder_Full_Restore.txt ফাইলটি খুলে সব লেখা কপি করে এখানে পেস্ট করুন...", multiline=True, min_lines=5, max_lines=8, text_size=11.5)

        def apply_paste(ev):
            raw = (paste_tf.value or "").strip()
            if not raw:
                self.show_snack("আগে ব্যাকআপ টেক্সট পেস্ট করুন!", is_error=True)
                return
            try:
                self._apply_json_restore_payload(raw)
                dlg.open = False
                self.show_home_screen()
                self.show_snack("All data restored successfully!")
            except Exception as ex:
                self.show_snack(f"Invalid backup text: {ex}", is_error=True)

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Manual Backup Restore", size=15, weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=290, spacing=6, controls=[ft.Text("Android সিকিউরিটি ব্লক করলে ফাইল ম্যানেজার থেকে EasyOrder_Full_Restore.txt ওপেন করে কপি-পেস্ট করুন:", size=11, color=self.theme["TEXT_MUTED"]), paste_tf]),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Restore Now", bgcolor=self.theme["ACCENT"], color="white", on_click=apply_paste)],
        )
        self._open_overlay(dlg)

    def restore_offline_backup(self, ev=None):
        candidate_dirs = [self.get_backup_dir(), self.get_private_backup_dir()]

        def do_restore():
            restored = False
            for folder in candidate_dirs:
                txt_file = os.path.join(folder, "EasyOrder_Full_Restore.txt")
                try:
                    if os.path.exists(txt_file):
                        with open(txt_file, "r", encoding="utf-8") as jf:
                            self._apply_json_restore_payload(jf.read())
                        restored = True
                        break
                except Exception:
                    pass
            if not restored:
                for folder in candidate_dirs:
                    try:
                        if self._restore_from_csv_folder(folder):
                            restored = True
                            break
                    except Exception:
                        pass
            if not restored:
                for folder in candidate_dirs:
                    db_file = os.path.join(folder, "easyorder_backup.db")
                    try:
                        if os.path.exists(db_file):
                            self.conn.commit()
                            self.conn.close()
                            db_dst = self.get_db_path()
                            for suffix in ("-wal", "-shm"):
                                if os.path.exists(db_dst + suffix):
                                    try:
                                        os.remove(db_dst + suffix)
                                    except Exception:
                                        pass
                            shutil.copy2(db_file, db_dst)
                            self.init_db()
                            restored = True
                            break
                    except Exception:
                        self.init_db()

            if restored:
                self.show_home_screen()
                self.show_snack("All data restored successfully!")
            else:
                self._open_manual_paste_restore_dialog()

        self.show_confirm_dialog("Restore Backup", "EasyOrder_Backup থেকে আগের সব ডাটা ফিরিয়ে আনবেন? বর্তমান ডাটা রিপ্লেস হবে।", do_restore, yes_color=self.theme["ACCENT"])
