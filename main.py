import flet as ft
import sqlite3
import os
import json
import traceback
from datetime import datetime, timedelta

if hasattr(ft, "Padding"):
    ft.padding = ft.Padding
if hasattr(ft, "Margin"):
    ft.margin = ft.Margin
if hasattr(ft, "Border"):
    ft.border = ft.Border
if hasattr(ft, "BorderRadius"):
    ft.border_radius = ft.BorderRadius

if hasattr(ft, "Alignment"):
    class _AlignmentCompat(ft.Alignment):
        center = ft.Alignment(0, 0)
    ft.alignment = _AlignmentCompat

if not hasattr(ft, "ElevatedButton"):
    _BaseBtn = getattr(ft, "Button", getattr(ft, "FilledButton", ft.Container))
    class _ElevatedButtonCompat(_BaseBtn):
        def __init__(self, text=None, **kwargs):
            if text is not None and "content" not in kwargs:
                kwargs["content"] = ft.Text(text) if _BaseBtn is ft.Container else text
            super().__init__(**kwargs)
    ft.ElevatedButton = _ElevatedButtonCompat

LIGHT_THEME = {
    "BG_COLOR": "#F4F6F9",
    "CARD_BG": "#FFFFFF",
    "PRIMARY": "#1E3A8A",
    "SECONDARY": "#2563EB",
    "TOP_BAR_BG": "#2563EB",
    "ACCENT": "#10B981",
    "DANGER": "#EF4444",
    "WARNING": "#F59E0B",
    "TEXT_DARK": "#1F2937",
    "TEXT_MUTED": "#6B7280",
    "BORDER_COLOR": "#E5E7EB",
    "BTN_NEUTRAL": "#E2E8F0",
    "STRIP_BG": "#EFF6FF",
    "ENTRY_BG": "#FFFFFF",
    "HIGHLIGHT_BG": "#ECFDF5",
}

DARK_THEME = {
    "BG_COLOR": "#0F172A",
    "CARD_BG": "#1E293B",
    "PRIMARY": "#1D4ED8",
    "SECONDARY": "#3B82F6",
    "TOP_BAR_BG": "#1E40AF",
    "ACCENT": "#10B981",
    "DANGER": "#EF4444",
    "WARNING": "#F59E0B",
    "TEXT_DARK": "#F1F5F9",
    "TEXT_MUTED": "#94A3B8",
    "BORDER_COLOR": "#334155",
    "BTN_NEUTRAL": "#334155",
    "STRIP_BG": "#1E3A8A",
    "ENTRY_BG": "#0F172A",
    "HIGHLIGHT_BG": "#064E3B",
}

class SalesmanOrderAppPro:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Easy Order"
        self.page.padding = 0
        self.page.spacing = 0

        self.is_dark_mode = False
        self.theme = LIGHT_THEME
        self.is_logged_in = False

        self.cart = []
        self.shop_name = ""
        self.shop_phone = ""
        self.shop_address = ""
        self.order_discount = 0.0
        self.selected_area_filter = "All"

        now_dt = datetime.now()
        today_str = now_dt.strftime("%Y-%m-%d")
        self.orders_filter_date = today_str
        self.summary_filter_date = today_str
        self.report_filter_month = now_dt.strftime("%Y-%m")
        self.current_tab = "Home"

        self.top_status_strip = ft.Container(height=28, bgcolor=self.theme["TOP_BAR_BG"])
        self.frozen_top = ft.Column(spacing=0)
        self.body_area = ft.Column(spacing=6, expand=True, scroll=ft.ScrollMode.AUTO)
        self.floating_bottom = ft.Column(spacing=0)
        self.nav_bar = ft.Row(spacing=0)

        self.init_db()
        self.apply_theme()
        self.setup_layout()

        if self.get_login_required():
            self.show_login_screen()
        else:
            self.is_logged_in = True
            self.show_home_screen()

    def apply_theme(self):
        self.theme = DARK_THEME if self.is_dark_mode else LIGHT_THEME
        self.page.bgcolor = self.theme["BG_COLOR"]
        self.page.theme_mode = ft.ThemeMode.DARK if self.is_dark_mode else ft.ThemeMode.LIGHT
        if hasattr(self, "top_status_strip"):
            self.top_status_strip.bgcolor = self.theme["TOP_BAR_BG"]

    def toggle_dark_mode(self, e=None):
        self.is_dark_mode = not self.is_dark_mode
        self.apply_theme()
        if self.is_logged_in:
            self.show_home_screen()
        else:
            self.show_login_screen()

    def get_db_path(self):
        storage_dir = os.getenv("FLET_APP_STORAGE_DATA")
        if storage_dir:
            try:
                os.makedirs(storage_dir, exist_ok=True)
                return os.path.join(storage_dir, "salesman_orders.db")
            except Exception:
                pass
        return "salesman_orders.db"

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

    def get_daily_shop_target(self):
        try:
            return max(1, int(self.get_setting("daily_shop_target", "15")))
        except ValueError:
            return 15

    def get_daily_order_target(self):
        try:
            return max(1.0, float(self.get_setting("daily_order_target", "10000")))
        except ValueError:
            return 10000.0

    def init_db(self):
        self.conn = sqlite3.connect(self.get_db_path(), check_same_thread=False)
        self.cursor = self.conn.cursor()

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        self.cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('login_required', '0')")
        self.cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('daily_shop_target', '15')")
        self.cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('daily_order_target', '10000')")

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
                category TEXT NOT NULL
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
            CREATE TABLE IF NOT EXISTS daily_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                note_date TEXT NOT NULL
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
                ("Soybean Oil 5L", 820.0, "Edible Oil"),
                ("Soybean Oil 1L", 168.0, "Edible Oil"),
                ("Mustard Oil 500ml", 145.0, "Edible Oil"),
                ("Miniket Rice 25kg", 1750.0, "Rice & Grains"),
                ("Chinigura Rice 1kg", 135.0, "Rice & Grains"),
                ("Red Lentils (Dal) 1kg", 130.0, "Rice & Grains"),
                ("Potato Chips 20g", 15.0, "Snacks"),
                ("Chocolate Biscuit", 30.0, "Snacks"),
                ("Mango Juice 250ml", 25.0, "Beverages"),
                ("Mineral Water 500ml", 20.0, "Beverages"),
            ]
            self.cursor.executemany(
                "INSERT INTO products (name, price, category) VALUES (?, ?, ?)",
                sample_products,
            )
            self.conn.commit()

    def _find_bangla_font(self):
        base_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
        candidates = [
            os.path.join(base_dir, "assets", "font.ttf"),
            os.path.join(base_dir, "font.ttf"),
            os.path.join(os.getcwd(), "assets", "font.ttf"),
            os.path.join(os.getcwd(), "font.ttf"),
            "/storage/emulated/0/Download/font.ttf",
            "/storage/emulated/0/Download/Kalpurush.ttf",
        ]
        for path in candidates:
            if path and os.path.isfile(path) and os.path.getsize(path) > 10000:
                return path
        return None

    def _pdf_escape(self, text):
        safe = "".join(c if 32 <= ord(c) < 127 else "?" for c in str(text))
        return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def _get_pdf_dir(self):
        p_dir = "/storage/emulated/0/Download/Easy_Order_PDF"
        try:
            os.makedirs(p_dir, exist_ok=True)
            return p_dir
        except Exception:
            fallback = os.getenv("FLET_APP_STORAGE_DATA") or os.getcwd()
            os.makedirs(fallback, exist_ok=True)
            return fallback

    def _create_native_bangla_pdf(self, out_path, font_path, header_title, meta_lines, table_rows, footer_lines):
        from fpdf import FPDF

        pdf = FPDF(orientation="P", unit="mm", format="A5")
        pdf.set_auto_page_break(auto=True, margin=10)
        pdf.set_margins(8, 8, 8)
        pdf.add_page()

        pdf.add_font("BanglaFont", style="", fname=font_path)
        pdf.add_font("BanglaFont", style="B", fname=font_path)
        try:
            pdf.set_text_shaping(use_shaping_engine=True)
        except Exception:
            pass

        # Chrome-style Rounded Navy Header Banner (Width 132mm on 148mm A5)
        pdf.set_fill_color(30, 58, 138)
        try:
            pdf.rect(8, 8, 132, 20, style="F", round_corners=True, corner_radius=3)
        except Exception:
            pdf.rect(8, 8, 132, 20, style="F")

        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(13, 11)
        pdf.set_font("BanglaFont", style="B", size=14)
        pdf.cell(122, 7, "EASY ORDER", new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(13)
        pdf.set_font("BanglaFont", style="", size=9.5)
        pdf.cell(122, 5, str(header_title), new_x="LMARGIN", new_y="NEXT")

        # Meta Info Lines
        pdf.set_y(31)
        pdf.set_text_color(31, 41, 55)
        pdf.set_font("BanglaFont", style="", size=9.5)
        for m_line in meta_lines:
            pdf.set_x(9)
            pdf.cell(130, 5.5, str(m_line), new_x="LMARGIN", new_y="NEXT")

        pdf.ln(2.5)
        # Compact Table Header (Total 132mm: 10 + 64 + 21 + 13 + 24)
        pdf.set_fill_color(232, 240, 252)
        pdf.set_text_color(30, 58, 138)
        pdf.set_font("BanglaFont", style="B", size=9.5)
        pdf.set_x(8)
        pdf.cell(10, 7.5, "SL", border="B", align="C", fill=True)
        pdf.cell(64, 7.5, "Product / বিবরণ", border="B", align="L", fill=True)
        pdf.cell(21, 7.5, "Rate", border="B", align="R", fill=True)
        pdf.cell(13, 7.5, "Qty", border="B", align="C", fill=True)
        pdf.cell(24, 7.5, "Amount", border="B", align="R", fill=True, new_x="LMARGIN", new_y="NEXT")

        # Table Rows
        pdf.set_text_color(31, 41, 55)
        pdf.set_font("BanglaFont", style="", size=9.5)
        pdf.set_draw_color(225, 228, 232)
        for idx, (p_name, rate_str, qty_str, amt_str) in enumerate(table_rows, start=1):
            pdf.set_x(8)
            disp_name = (str(p_name)[:32] + "..") if len(str(p_name)) > 34 else str(p_name)
            pdf.cell(10, 7, str(idx), border="B", align="C")
            pdf.cell(64, 7, disp_name, border="B", align="L")
            pdf.cell(21, 7, str(rate_str), border="B", align="R")
            pdf.cell(13, 7, str(qty_str), border="B", align="C")
            pdf.cell(24, 7, str(amt_str), border="B", align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(3.5)
        # Chrome-style Green Summary Box
        for f_idx, f_line in enumerate(footer_lines):
            is_last = f_idx == len(footer_lines) - 1
            pdf.set_x(8)
            if is_last:
                pdf.set_fill_color(236, 253, 245)
                pdf.set_text_color(5, 120, 87)
                pdf.set_font("BanglaFont", style="B", size=10.5)
                pdf.cell(132, 8.5, str(f_line) + "  ", border=0, align="R", fill=True, new_x="LMARGIN", new_y="NEXT")
            else:
                pdf.set_text_color(31, 41, 55)
                pdf.set_font("BanglaFont", style="", size=9.5)
                pdf.cell(132, 6, str(f_line) + "  ", border=0, align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(3)
        pdf.set_x(9)
        pdf.set_text_color(115, 128, 148)
        pdf.set_font("BanglaFont", style="", size=7.5)
        pdf.cell(130, 5, "Generated by Easy Order Mobile App", align="L")

        pdf.output(out_path)

    def create_invoice_pdf(self, filename, header_title, meta_lines, table_rows, footer_lines):
        pdf_dir = self._get_pdf_dir()
        safe_name = "".join(c if c.isalnum() or c in ("_", "-", ".") else "_" for c in filename)
        out_path = os.path.join(pdf_dir, safe_name)

        font_path = self._find_bangla_font()
        if font_path:
            try:
                self._create_native_bangla_pdf(out_path, font_path, header_title, meta_lines, table_rows, footer_lines)
                return out_path, safe_name
            except Exception as pdf_ex:
                self.show_snack(f"PDF Font Note: {pdf_ex}", is_error=True)

        pages_cmds = []
        cmds = []

        def start_page():
            nonlocal cmds
            cmds = []
            cmds.append("0.118 0.227 0.541 rg 36 742 523 64 re f")
            cmds.append("1 1 1 rg BT /F2 17 Tf 50 778 Td (EASY ORDER) Tj ET")
            cmds.append(f"1 1 1 rg BT /F1 11 Tf 50 758 Td ({self._pdf_escape(header_title)}) Tj ET")

        start_page()
        y = 720
        cmds.append("0.12 0.16 0.22 rg")
        for m_line in meta_lines:
            cmds.append(f"BT /F1 10 Tf 42 {y} Td ({self._pdf_escape(m_line)}) Tj ET")
            y -= 15

        y -= 6
        cmds.append(f"0.91 0.94 0.99 rg 36 {y - 6} 523 22 re f")
        cmds.append("0.118 0.227 0.541 rg")
        cmds.append(f"BT /F2 10 Tf 44 {y} Td (SL) Tj ET")
        cmds.append(f"BT /F2 10 Tf 75 {y} Td (PRODUCT DESCRIPTION) Tj ET")
        cmds.append(f"BT /F2 10 Tf 335 {y} Td (RATE) Tj ET")
        cmds.append(f"BT /F2 10 Tf 415 {y} Td (QTY) Tj ET")
        cmds.append(f"BT /F2 10 Tf 475 {y} Td (AMOUNT) Tj ET")
        y -= 24
        cmds.append("0.12 0.16 0.22 rg")
        for idx, (p_name, rate_str, qty_str, amt_str) in enumerate(table_rows, start=1):
            if y < 110:
                pages_cmds.append("\n".join(cmds))
                start_page()
                y = 715
                cmds.append("0.12 0.16 0.22 rg")

            short_name = (p_name[:38] + "..") if len(p_name) > 40 else p_name
            cmds.append(f"BT /F1 10 Tf 44 {y} Td ({idx}) Tj ET")
            cmds.append(f"BT /F1 10 Tf 75 {y} Td ({self._pdf_escape(short_name)}) Tj ET")
            cmds.append(f"BT /F1 10 Tf 335 {y} Td ({self._pdf_escape(rate_str)}) Tj ET")
            cmds.append(f"BT /F1 10 Tf 415 {y} Td ({self._pdf_escape(qty_str)}) Tj ET")
            cmds.append(f"BT /F1 10 Tf 475 {y} Td ({self._pdf_escape(amt_str)}) Tj ET")
            cmds.append(f"0.85 0.87 0.90 RG 0.5 w 36 {y - 6} m 559 {y - 6} l S")
            y -= 20

        y -= 8
        for f_idx, f_line in enumerate(footer_lines):
            is_last = f_idx == len(footer_lines) - 1
            if is_last:
                cmds.append(f"0.92 0.99 0.96 rg 340 {y - 6} 219 22 re f")
                cmds.append("0.02 0.47 0.34 rg")
                cmds.append(f"BT /F2 11 Tf 350 {y} Td ({self._pdf_escape(f_line)}) Tj ET")
            else:
                cmds.append("0.12 0.16 0.22 rg")
                cmds.append(f"BT /F1 10 Tf 350 {y} Td ({self._pdf_escape(f_line)}) Tj ET")
            y -= 18

        cmds.append("0.45 0.50 0.58 rg BT /F1 8 Tf 42 42 Td (Generated by Easy Order Mobile App) Tj ET")
        pages_cmds.append("\n".join(cmds))

        objects = []
        objects.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        num_pages = len(pages_cmds)
        page_refs = " ".join(f"{5 + i * 2} 0 R" for i in range(num_pages))
        objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{page_refs}] /Count {num_pages} >>\nendobj\n")
        objects.append("3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
        objects.append("4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n")

        for i, stream_str in enumerate(pages_cmds):
            p_obj = 5 + i * 2
            c_obj = p_obj + 1
            stream_bytes = stream_str.encode("latin-1", errors="replace")
            objects.append(
                f"{p_obj} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {c_obj} 0 R >>\nendobj\n"
            )
            objects.append(
                f"{c_obj} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n{stream_str}\nendstream\nendobj\n"
            )

        pdf_out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(pdf_out))
            pdf_out.extend(obj.encode("latin-1", errors="replace"))

        xref_pos = len(pdf_out)
        pdf_out.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
        pdf_out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            pdf_out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

        trailer = (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        )
        pdf_out.extend(trailer.encode("latin-1"))

        with open(out_path, "wb") as f:
            f.write(pdf_out)

        return out_path, safe_name

    def _empty_state_card(self, icon_name, title, subtitle):
        icon_fg = "#60A5FA" if self.is_dark_mode else self.theme["SECONDARY"]
        badge_bg = "#1E293B" if self.is_dark_mode else self.theme["STRIP_BG"]
        return ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=10),
            padding=ft.padding.symmetric(horizontal=20, vertical=24),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=12,
            alignment=ft.alignment.center,
            content=ft.Column(
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=54,
                        height=54,
                        border_radius=27,
                        bgcolor=badge_bg,
                        alignment=ft.alignment.center,
                        content=ft.Icon(icon_name, size=28, color=icon_fg),
                    ),
                    ft.Text(
                        title,
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=self.theme["TEXT_DARK"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        subtitle,
                        size=11,
                        color=self.theme["TEXT_MUTED"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    def _shop_avatar(self, shop_name, size=34):
        letter = (shop_name.strip()[0].upper()) if shop_name and shop_name.strip() else "S"
        palette = ["#2563EB", "#0D9488", "#D97706", "#7C3AED", "#DB2777", "#059669"]
        bg = palette[sum(ord(c) for c in shop_name) % len(palette)] if shop_name else "#2563EB"
        return ft.Container(
            width=size,
            height=size,
            border_radius=size // 2,
            bgcolor=bg,
            alignment=ft.alignment.center,
            content=ft.Text(letter, color="white", weight=ft.FontWeight.BOLD, size=14),
        )

    def _call_shop(self, phone):
        clean_p = (phone or "").strip()
        if not clean_p or clean_p == "N/A":
            self.show_snack("No phone number saved for this shop!", is_error=True)
            return
        try:
            self.page.launch_url(f"tel:{clean_p}")
        except Exception:
            self.show_info_dialog("Shop Phone", f"Call Number:\n{clean_p}")

    def show_print_preview_dialog(self, title, text):
        def close_dlg(e):
            dlg.open = False
            self.page.update()

        tf = ft.TextField(
            value=text,
            multiline=True,
            read_only=True,
            min_lines=7,
            max_lines=13,
            text_size=12,
        )

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text(title, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                width=300,
                spacing=6,
                controls=[
                    ft.Text("Saved to Download/Salesman_Print. Select & Copy below to share or print via RawBT:", size=11, color=self.theme["TEXT_MUTED"]),
                    tf,
                ],
            ),
            actions=[
                ft.ElevatedButton("Close", bgcolor=self.theme["PRIMARY"], color="white", on_click=close_dlg),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def send_to_bluetooth_printer(self, receipt_text, title="Print Receipt"):
        print_dir = "/storage/emulated/0/Download/Salesman_Print"
        try:
            os.makedirs(print_dir, exist_ok=True)
        except Exception:
            print_dir = os.getenv("FLET_APP_STORAGE_DATA") or os.getcwd()

        file_path = os.path.join(print_dir, "latest_print_receipt.txt")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(receipt_text)
        except Exception:
            pass

        self.show_print_preview_dialog(f"{title} / Share", receipt_text)

    def show_snack(self, msg, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(msg, color="white", weight=ft.FontWeight.BOLD),
            bgcolor=self.theme["DANGER"] if is_error else self.theme["ACCENT"],
            duration=2000,
        )
        self.page.overlay.append(snack)
        snack.open = True
        self.page.update()

    def show_info_dialog(self, title, message):
        def close_dlg(e):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text(title, weight=ft.FontWeight.BOLD),
            content=ft.Text(message),
            actions=[ft.TextButton("OK", on_click=close_dlg)],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def show_confirm_dialog(self, title, message, on_yes):
        def handle_yes(e):
            dlg.open = False
            self.page.update()
            on_yes()

        def handle_no(e):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text(title, weight=ft.FontWeight.BOLD),
            content=ft.Text(message),
            actions=[
                ft.TextButton("No", on_click=handle_no),
                ft.ElevatedButton(
                    "Yes",
                    bgcolor=self.theme["DANGER"],
                    color="white",
                    on_click=handle_yes,
                ),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def open_date_picker(self, current_date_str, on_select_callback):
        try:
            dt = datetime.strptime(current_date_str, "%Y-%m-%d")
        except ValueError:
            dt = datetime.now()

        yr_tf = ft.TextField(label="Year", value=str(dt.year), width=85, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)
        mo_tf = ft.TextField(label="Month", value=f"{dt.month:02d}", width=70, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)
        dy_tf = ft.TextField(label="Day", value=f"{dt.day:02d}", width=70, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)

        def pick_quick(days_ago):
            chosen = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            dlg.open = False
            self.page.update()
            on_select_callback(chosen)

        def apply_custom(ev):
            try:
                y = int(yr_tf.value.strip())
                m = int(mo_tf.value.strip())
                d = int(dy_tf.value.strip())
                chosen = datetime(y, m, d).strftime("%Y-%m-%d")
                dlg.open = False
                self.page.update()
                on_select_callback(chosen)
            except Exception:
                self.show_snack("Invalid date! Check Year, Month, Day.", is_error=True)

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Select Date", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Row(
                        spacing=6,
                        controls=[
                            ft.Container(
                                expand=True,
                                bgcolor=self.theme["ACCENT"],
                                border_radius=6,
                                padding=ft.padding.symmetric(vertical=10, horizontal=4),
                                alignment=ft.alignment.center,
                                on_click=lambda e: pick_quick(0),
                                content=ft.Text("Today", color="white", size=12, weight=ft.FontWeight.BOLD),
                            ),
                            ft.Container(
                                expand=True,
                                bgcolor=self.theme["SECONDARY"],
                                border_radius=6,
                                padding=ft.padding.symmetric(vertical=10, horizontal=4),
                                alignment=ft.alignment.center,
                                on_click=lambda e: pick_quick(1),
                                content=ft.Text("Yesterday", color="white", size=12, weight=ft.FontWeight.BOLD),
                            ),
                        ],
                    ),
                    ft.Text("Or enter custom date:", size=12, color=self.theme["TEXT_MUTED"]),
                    ft.Row(spacing=6, controls=[yr_tf, mo_tf, dy_tf]),
                ],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dlg),
                ft.ElevatedButton("Apply", bgcolor=self.theme["PRIMARY"], color="white", on_click=apply_custom),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()


    def setup_layout(self):
        self.page.controls.clear()
        self.page.add(
            self.top_status_strip,
            self.frozen_top,
            self.body_area,
            self.floating_bottom,
            self.nav_bar,
        )

    def update_nav_bar(self, active_tab):
        self.current_tab = active_tab
        tabs = [
            ("Home", ft.Icons.HOME_ROUNDED, self.show_home_screen),
            ("Order", ft.Icons.ADD_SHOPPING_CART_ROUNDED, self.show_order_screen),
            ("Orders", ft.Icons.RECEIPT_LONG_ROUNDED, self.show_orders_list_screen),
            ("Godown", ft.Icons.INVENTORY_2_ROUNDED, self.show_summary_screen),
        ]
        self.nav_bar.controls.clear()
        for name, icon_name, cmd in tabs:
            is_active = name == active_tab
            btn = ft.Container(
                bgcolor=self.theme["SECONDARY"] if is_active else self.theme["PRIMARY"],
                padding=ft.padding.symmetric(vertical=8),
                expand=True,
                on_click=lambda e, fn=cmd: fn(),
                content=ft.Column(
                    spacing=2,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(icon_name, color="white", size=20),
                        ft.Text(
                            name,
                            color="white",
                            weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL,
                            size=11,
                        ),
                    ],
                ),
            )
            self.nav_bar.controls.append(btn)

    def _back_btn(self, on_click_fn, bg=None, fg="white"):
        return ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            icon_color=fg,
            bgcolor=bg if bg else self.theme["PRIMARY"],
            icon_size=20,
            tooltip="Back",
            on_click=on_click_fn,
        )

    def clear_body(self, scrollable=True):
        self.frozen_top.controls.clear()
        self.body_area.controls.clear()
        self.floating_bottom.controls.clear()
        self.body_area.scroll = ft.ScrollMode.AUTO if scrollable else None


    def show_login_screen(self, e=None):
        self.is_logged_in = False
        self.nav_bar.controls.clear()
        self.clear_body(scrollable=False)

        top_bar = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.WB_SUNNY if self.is_dark_mode else ft.Icons.NIGHTLIGHT_ROUND,
                        icon_color="#FBBF24" if self.is_dark_mode else "#1E3A8A",
                        icon_size=26,
                        tooltip="Switch Theme",
                        on_click=self.toggle_dark_mode,
                    ),
                ],
            ),
        )

        u_tf = ft.TextField(
            label="Username",
            prefix_icon=ft.Icons.PERSON,
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            text_size=14,
        )
        p_tf = ft.TextField(
            label="Password",
            prefix_icon=ft.Icons.LOCK,
            password=True,
            can_reveal_password=True,
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            text_size=14,
        )

        def do_login(ev):
            u_val = u_tf.value.strip()
            p_val = p_tf.value.strip()
            if not u_val or not p_val:
                self.show_snack("Enter both Username and Password!", is_error=True)
                return

            self.cursor.execute(
                "SELECT id FROM admin_auth WHERE username=? AND password=?",
                (u_val, p_val),
            )
            if self.cursor.fetchone():
                self.is_logged_in = True
                self.show_home_screen()
                self.show_snack("Login Successful!")
            else:
                self.show_snack("Invalid Username or Password!", is_error=True)

        title_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        login_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=22),
            padding=22,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=12,
            content=ft.Column(
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.LOCK_PERSON, size=48, color=title_fg),
                    ft.Text("Easy Order", size=22, weight=ft.FontWeight.BOLD, color=title_fg),
                    ft.Text("Admin Login", size=12, color=self.theme["TEXT_MUTED"]),
                    u_tf,
                    p_tf,
                    ft.ElevatedButton(
                        "Login",
                        bgcolor=self.theme["PRIMARY"],
                        color="white",
                        width=320,
                        on_click=do_login,
                    ),
                ],
            ),
        )

        center_box = ft.Container(
            expand=True,
            alignment=ft.alignment.center,
            content=login_card,
        )

        self.body_area.controls.extend([top_bar, center_box])
        self.page.update()


    def _get_backup_dir(self):
        b_dir = "/storage/emulated/0/Download/Easy_Order_Backup"
        try:
            os.makedirs(b_dir, exist_ok=True)
            return b_dir
        except Exception:
            fallback = os.getenv("FLET_APP_STORAGE_DATA") or os.getcwd()
            os.makedirs(fallback, exist_ok=True)
            return fallback

    def _collect_backup_payload(self):
        self.cursor.execute("SELECT name, price, category FROM products")
        products = [{"name": r[0], "price": r[1], "category": r[2]} for r in self.cursor.fetchall()]

        self.cursor.execute("SELECT name, phone, address, area FROM shops")
        shops = [{"name": r[0], "phone": r[1], "address": r[2], "area": r[3] or ""} for r in self.cursor.fetchall()]

        self.cursor.execute("SELECT shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount FROM orders")
        orders = [
            {
                "shop_name": r[0],
                "shop_phone": r[1],
                "shop_address": r[2],
                "product_name": r[3],
                "quantity": r[4],
                "total_price": r[5],
                "order_date": r[6],
                "discount": r[7] or 0.0,
            }
            for r in self.cursor.fetchall()
        ]

        self.cursor.execute("SELECT title, content, note_date FROM daily_notes")
        notes = [{"title": r[0], "content": r[1], "note_date": r[2]} for r in self.cursor.fetchall()]

        self.cursor.execute("SELECT shop_name, shop_phone, entry_type, amount, note, entry_date FROM due_ledger")
        dues = [
            {
                "shop_name": r[0],
                "shop_phone": r[1] or "",
                "entry_type": r[2],
                "amount": r[3],
                "note": r[4] or "",
                "entry_date": r[5],
            }
            for r in self.cursor.fetchall()
        ]

        return {
            "app": "Easy Order",
            "backup_time": datetime.now().strftime("%Y-%m-%d %I:%M %p"),
            "products": products,
            "shops": shops,
            "orders": orders,
            "daily_notes": notes,
            "due_ledger": dues,
        }

    def backup_data_safe(self, e=None):
        try:
            payload = self._collect_backup_payload()
            b_dir = self._get_backup_dir()
            today_tag = datetime.now().strftime("%Y-%m-%d")
            dated_path = os.path.join(b_dir, f"easy_order_backup_{today_tag}.json")
            latest_path = os.path.join(b_dir, "latest_backup.json")

            for fpath in (dated_path, latest_path):
                with open(fpath, "w", encoding="utf-8") as f:
                    json.dump(payload, f, ensure_ascii=False, indent=2)

            self.show_info_dialog(
                "Backup Successful",
                f"Saved to Download/Easy_Order_Backup/\n\n"
                f"• Orders: {len(payload['orders'])}\n"
                f"• Shops: {len(payload['shops'])}\n"
                f"• Products: {len(payload['products'])}\n"
                f"• Due Entries: {len(payload['due_ledger'])}\n"
                f"• Notes: {len(payload['daily_notes'])}",
            )
        except Exception as ex:
            self.show_info_dialog("Backup Error", f"Could not create backup: {ex}")

    def restore_data_safe(self, e=None):
        b_dir = self._get_backup_dir()
        latest_path = os.path.join(b_dir, "latest_backup.json")

        if not os.path.exists(latest_path):
            self.show_info_dialog(
                "No Backup Found",
                "No backup file found at:\nDownload/Easy_Order_Backup/latest_backup.json",
            )
            return

        try:
            with open(latest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as ex:
            self.show_info_dialog("Invalid Backup File", f"Backup file is corrupted: {ex}")
            return

        if not isinstance(data, dict) or data.get("app") != "Easy Order":
            self.show_info_dialog("Invalid File", "This file is not a valid Easy Order backup!")
            return

        prods = data.get("products", [])
        shops = data.get("shops", [])
        orders = data.get("orders", [])
        notes = data.get("daily_notes", [])
        dues = data.get("due_ledger", [])

        if len(prods) == 0 and len(shops) == 0 and len(orders) == 0 and len(notes) == 0 and len(dues) == 0:
            self.show_info_dialog("Empty Backup", "Backup file has 0 records! Restore cancelled to protect current data.")
            return

        b_time = data.get("backup_time", "Unknown")

        def apply_restore():
            try:
                safety_path = os.path.join(b_dir, "auto_safety_before_restore.json")
                with open(safety_path, "w", encoding="utf-8") as sf:
                    json.dump(self._collect_backup_payload(), sf, ensure_ascii=False, indent=2)

                if prods:
                    self.cursor.execute("DELETE FROM products")
                    self.cursor.executemany(
                        "INSERT INTO products (name, price, category) VALUES (?, ?, ?)",
                        [(p["name"], p["price"], p["category"]) for p in prods],
                    )

                if shops:
                    self.cursor.execute("DELETE FROM shops")
                    self.cursor.executemany(
                        "INSERT OR IGNORE INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)",
                        [(s["name"], s.get("phone", ""), s.get("address", ""), s.get("area", "")) for s in shops],
                    )

                if orders:
                    self.cursor.execute("DELETE FROM orders")
                    self.cursor.executemany(
                        "INSERT INTO orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [
                            (
                                o["shop_name"],
                                o.get("shop_phone", ""),
                                o.get("shop_address", ""),
                                o["product_name"],
                                o["quantity"],
                                o["total_price"],
                                o["order_date"],
                                o.get("discount", 0.0),
                            )
                            for o in orders
                        ],
                    )

                if notes:
                    self.cursor.execute("DELETE FROM daily_notes")
                    self.cursor.executemany(
                        "INSERT INTO daily_notes (title, content, note_date) VALUES (?, ?, ?)",
                        [(n["title"], n["content"], n["note_date"]) for n in notes],
                    )

                if dues:
                    self.cursor.execute("DELETE FROM due_ledger")
                    self.cursor.executemany(
                        "INSERT INTO due_ledger (shop_name, shop_phone, entry_type, amount, note, entry_date) VALUES (?, ?, ?, ?, ?, ?)",
                        [
                            (
                                d["shop_name"],
                                d.get("shop_phone", ""),
                                d["entry_type"],
                                d["amount"],
                                d.get("note", ""),
                                d["entry_date"],
                            )
                            for d in dues
                        ],
                    )

                self.conn.commit()
                self.show_home_screen()
                self.show_snack("All data restored safely!")
            except Exception as ex:
                self.show_info_dialog("Restore Error", f"Failed to restore: {ex}")

        self.show_confirm_dialog(
            "Confirm Restore",
            f"Backup Date: {b_time}\n"
            f"• Orders: {len(orders)}\n"
            f"• Shops: {len(shops)}\n"
            f"• Products: {len(prods)}\n"
            f"• Due Entries: {len(dues)}\n"
            f"• Notes: {len(notes)}\n\n"
            "Restore this backup now?",
            apply_restore,
        )


    def open_settings_dialog(self, e=None):
        self.cursor.execute("SELECT username FROM admin_auth LIMIT 1")
        row = self.cursor.fetchone()
        cur_user = row[0] if row else "admin"

        login_state = [self.get_login_required()]

        knob_color = "#FFFFFF" if self.is_dark_mode else "#111827"
        track_border = "#FFFFFF" if self.is_dark_mode else "#111827"

        switch_knob = ft.Container(
            width=18,
            height=18,
            border_radius=9,
            bgcolor="white" if login_state[0] else knob_color,
        )
        switch_row = ft.Row(
            alignment=ft.MainAxisAlignment.END if login_state[0] else ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[switch_knob],
        )
        switch_pill = ft.Container(
            width=50,
            height=26,
            border_radius=13,
            padding=ft.padding.symmetric(horizontal=3),
            bgcolor=self.theme["ACCENT"] if login_state[0] else "transparent",
            border=ft.border.all(2, self.theme["ACCENT"] if login_state[0] else track_border),
            content=switch_row,
        )
        switch_status_txt = ft.Text(
            "ON" if login_state[0] else "OFF",
            size=11,
            weight=ft.FontWeight.BOLD,
            color=self.theme["ACCENT"] if login_state[0] else self.theme["TEXT_MUTED"],
        )

        def on_toggle_login(ev):
            login_state[0] = not login_state[0]
            self.set_login_required(login_state[0])
            is_on = login_state[0]

            switch_row.alignment = ft.MainAxisAlignment.END if is_on else ft.MainAxisAlignment.START
            switch_pill.bgcolor = self.theme["ACCENT"] if is_on else "transparent"
            switch_pill.border = ft.border.all(2, self.theme["ACCENT"] if is_on else track_border)
            switch_knob.bgcolor = "white" if is_on else knob_color
            switch_status_txt.value = "ON" if is_on else "OFF"
            switch_status_txt.color = self.theme["ACCENT"] if is_on else self.theme["TEXT_MUTED"]
            self.page.update()

        switch_pill.on_click = on_toggle_login

        target_tf = ft.TextField(
            label="Daily Shop Target",
            value=str(self.get_daily_shop_target()),
            keyboard_type=ft.KeyboardType.NUMBER,
            text_size=12,
            height=36,
            expand=True,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )

        def save_target(ev):
            try:
                t_val = max(1, int(target_tf.value.strip()))
                self.set_setting("daily_shop_target", str(t_val))
                dlg.open = False
                self.show_home_screen()
                self.show_snack(f"Daily shop target set to {t_val} shops!")
            except Exception:
                self.show_snack("Enter a valid number!", is_error=True)

        order_target_tf = ft.TextField(
            label="Daily Order Target (৳)",
            value=f"{self.get_daily_order_target():g}",
            keyboard_type=ft.KeyboardType.NUMBER,
            text_size=12,
            height=36,
            expand=True,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )

        def save_order_target(ev):
            try:
                o_val = max(1.0, float(order_target_tf.value.strip()))
                self.set_setting("daily_order_target", str(o_val))
                dlg.open = False
                self.show_home_screen()
                self.show_snack(f"Daily order target set to ৳ {o_val:,.0f}!")
            except Exception:
                self.show_snack("Enter a valid amount!", is_error=True)

        old_pass_tf = ft.TextField(
            label="Old Password *",
            password=True,
            can_reveal_password=True,
            text_size=12,
            height=36,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )
        new_user_tf = ft.TextField(
            label="New Username *",
            value=cur_user,
            text_size=12,
            height=36,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )
        new_pass_tf = ft.TextField(
            label="New Password *",
            password=True,
            can_reveal_password=True,
            text_size=12,
            height=36,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )

        def save_credentials(ev):
            old_p = old_pass_tf.value.strip()
            new_u = new_user_tf.value.strip()
            new_p = new_pass_tf.value.strip()

            if not old_p or not new_u or not new_p:
                self.show_snack("Please fill all fields!", is_error=True)
                return

            self.cursor.execute("SELECT id, password FROM admin_auth LIMIT 1")
            auth_row = self.cursor.fetchone()
            if not auth_row or auth_row[1] != old_p:
                self.show_snack("Old password is incorrect!", is_error=True)
                return

            self.cursor.execute(
                "UPDATE admin_auth SET username=?, password=? WHERE id=?",
                (new_u, new_p, auth_row[0]),
            )
            self.conn.commit()
            dlg.open = False
            self.page.update()
            self.show_snack("Username & Password updated!")

        def handle_backup(ev):
            dlg.open = False
            self.page.update()
            self.backup_data_safe()

        def handle_restore(ev):
            dlg.open = False
            self.page.update()
            self.restore_data_safe()

        def do_logout(ev):
            dlg.open = False
            self.page.update()
            self.show_login_screen()
            self.show_snack("Logged out successfully!")

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        def compact_btn(label, bg, fn, exp=True):
            return ft.Container(
                expand=exp,
                height=33,
                padding=ft.padding.symmetric(horizontal=12),
                bgcolor=bg,
                border_radius=6,
                alignment=ft.alignment.center,
                on_click=fn,
                content=ft.Text(label, color="white", size=12, weight=ft.FontWeight.BOLD),
            )

        login_switch_box = ft.Container(
            padding=ft.padding.symmetric(horizontal=10, vertical=5),
            bgcolor=self.theme["BG_COLOR"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=1,
                        expand=True,
                        controls=[
                            ft.Text("App Lock / Login", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text("OFF = Direct Open, ON = Ask Login", size=10, color=self.theme["TEXT_MUTED"]),
                        ],
                    ),
                    ft.Row(
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[switch_status_txt, switch_pill],
                    ),
                ],
            ),
        )

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=10, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=6),
            actions_padding=ft.padding.only(left=16, right=16, top=2, bottom=6),
            title=ft.Text("Admin Settings", size=15, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                width=290,
                spacing=6,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    login_switch_box,
                    ft.Row(spacing=6, controls=[target_tf, compact_btn("Set", self.theme["PRIMARY"], save_target, exp=False)]),
                    ft.Row(spacing=6, controls=[order_target_tf, compact_btn("Set", self.theme["SECONDARY"], save_order_target, exp=False)]),
                    ft.Row(
                        spacing=6,
                        controls=[
                            compact_btn("Backup", self.theme["SECONDARY"], handle_backup),
                            compact_btn("Restore", self.theme["WARNING"], handle_restore),
                        ],
                    ),
                    ft.Divider(height=4, color=self.theme["BORDER_COLOR"]),
                    ft.Text("Change Login Credentials:", size=11, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_MUTED"]),
                    old_pass_tf,
                    new_user_tf,
                    new_pass_tf,
                    ft.Row(controls=[compact_btn("Update Login Info", self.theme["ACCENT"], save_credentials)]),
                    ft.Row(controls=[compact_btn("Logout / Lock App", self.theme["DANGER"], do_logout)]),
                ],
            ),
            actions=[
                ft.TextButton("Close", on_click=close_dlg),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()


    def show_home_screen(self, e=None):
        self.clear_body(scrollable=False)
        self.update_nav_bar("Home")
        today = datetime.now().strftime("%Y-%m-%d")

        hdr = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=6, bottom=0),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text(
                                "DASHBOARD",
                                size=19,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["TEXT_DARK"],
                            ),
                            ft.Text(
                                f"Date: {today}",
                                size=11,
                                color=self.theme["TEXT_MUTED"],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=0,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.WB_SUNNY if self.is_dark_mode else ft.Icons.NIGHTLIGHT_ROUND,
                                icon_color="#FBBF24" if self.is_dark_mode else "#1E3A8A",
                                icon_size=23,
                                tooltip="Theme",
                                on_click=self.toggle_dark_mode,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.SETTINGS,
                                icon_color="#60A5FA" if self.is_dark_mode else "#1E3A8A",
                                icon_size=23,
                                tooltip="Admin Settings",
                                on_click=self.open_settings_dialog,
                            ),
                        ],
                    ),
                ],
            ),
        )

        self.cursor.execute(
            "SELECT SUM(total_price), COUNT(DISTINCT shop_name), SUM(quantity), COUNT(DISTINCT product_name) FROM orders WHERE order_date=?",
            (today,),
        )
        res = self.cursor.fetchone()
        raw_sales = res[0] or 0.0
        today_shops = res[1] or 0
        today_qty = res[2] or 0
        today_unique_prods = res[3] or 0

        self.cursor.execute(
            "SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM orders WHERE order_date=? GROUP BY shop_name)",
            (today,),
        )
        today_disc = self.cursor.fetchone()[0] or 0.0
        today_sales = max(0.0, raw_sales - today_disc)

        self.cursor.execute("SELECT COUNT(*) FROM products")
        total_products = self.cursor.fetchone()[0] or 0

        def stat_card(title, val, accent_color, icon_name):
            icon_bg = "#0F172A" if self.is_dark_mode else self.theme["STRIP_BG"]
            return ft.Container(
                expand=True,
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=8,
                content=ft.Column(
                    spacing=0,
                    controls=[
                        ft.Container(height=3, bgcolor=accent_color),
                        ft.Container(
                            padding=ft.padding.symmetric(horizontal=8, vertical=6),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column(
                                        spacing=1,
                                        expand=True,
                                        controls=[
                                            ft.Text(title, size=10.5, color=self.theme["TEXT_MUTED"]),
                                            ft.Text(val, size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                        ],
                                    ),
                                    ft.Container(
                                        width=28,
                                        height=28,
                                        border_radius=7,
                                        bgcolor=icon_bg,
                                        alignment=ft.alignment.center,
                                        content=ft.Icon(icon_name, size=16, color=accent_color),
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            )

        stats_grid = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=1),
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            stat_card("Today's Ordered", f"৳ {today_sales:,.0f}", self.theme["SECONDARY"], ft.Icons.PAYMENTS_ROUNDED),
                            stat_card("Today's Shops", str(today_shops), self.theme["ACCENT"], ft.Icons.STOREFRONT_ROUNDED),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            stat_card("Today's SKU", f"{today_qty} pcs ({today_unique_prods})", self.theme["WARNING"], ft.Icons.SHOPPING_BAG_ROUNDED),
                            stat_card("Total Products", str(total_products), self.theme["PRIMARY"], ft.Icons.INVENTORY_2_ROUNDED),
                        ],
                    ),
                ],
            ),
        )

        shop_target = self.get_daily_shop_target()
        pct = min(1.0, today_shops / shop_target)
        pct_int = int(pct * 100)

        target_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=1),
            padding=ft.padding.symmetric(horizontal=10, vertical=7),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                f"Daily Shop Target: {today_shops} / {shop_target} Shops",
                                size=11.5,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["TEXT_DARK"],
                            ),
                            ft.Text(
                                f"{pct_int}%",
                                size=11.5,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["ACCENT"],
                            ),
                        ],
                    ),
                    ft.ProgressBar(
                        value=pct,
                        height=7,
                        color=self.theme["ACCENT"],
                        bgcolor=self.theme["BTN_NEUTRAL"],
                        border_radius=4,
                    ),
                ],
            ),
        )

        order_target = self.get_daily_order_target()
        ord_pct = min(1.0, today_sales / order_target)
        ord_pct_int = int(ord_pct * 100)

        order_target_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=1),
            padding=ft.padding.symmetric(horizontal=10, vertical=7),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                f"Daily Order Target: ৳ {today_sales:,.0f} / ৳ {order_target:,.0f}",
                                size=11.5,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["TEXT_DARK"],
                            ),
                            ft.Text(
                                f"{ord_pct_int}%",
                                size=11.5,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["SECONDARY"],
                            ),
                        ],
                    ),
                    ft.ProgressBar(
                        value=ord_pct,
                        height=7,
                        color=self.theme["SECONDARY"],
                        bgcolor=self.theme["BTN_NEUTRAL"],
                        border_radius=4,
                    ),
                ],
            ),
        )


        self.cursor.execute(
            "SELECT product_name, SUM(quantity) as q FROM orders WHERE order_date=? GROUP BY product_name ORDER BY q DESC LIMIT 1",
            (today,),
        )
        top_prod = self.cursor.fetchone()
        top_text = f"Top Item Today: {top_prod[0]} ({top_prod[1]} pcs)" if top_prod else "Top Item Today: None"

        self.cursor.execute(
            "SELECT shop_name FROM orders WHERE order_date=? ORDER BY id DESC LIMIT 1",
            (today,),
        )
        last_shop_row = self.cursor.fetchone()
        if last_shop_row:
            last_shop_name = last_shop_row[0]
            self.cursor.execute(
                "SELECT SUM(total_price), MAX(COALESCE(discount, 0)) FROM orders WHERE order_date=? AND shop_name=?",
                (today, last_shop_name),
            )
            l_row = self.cursor.fetchone()
            last_shop_total = max(0.0, (l_row[0] or 0.0) - (l_row[1] or 0.0))
            last_shop_text = f"Last Order Shop: {last_shop_name} (৳ {last_shop_total:,.0f})"
        else:
            last_shop_text = "Last Order Shop: No orders yet"

        hl_title_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        highlights_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=1),
            padding=ft.padding.symmetric(horizontal=10, vertical=7),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=2,
                controls=[
                    ft.Text("Quick Highlights", size=12, weight=ft.FontWeight.BOLD, color=hl_title_fg),
                    ft.Text(top_text, size=11.5, color=self.theme["TEXT_DARK"]),
                    ft.Text(last_shop_text, size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                ],
            ),
        )

        def card_action_btn(text, icon_name, icon_color, on_click):
            badge_bg = "#0F172A" if self.is_dark_mode else self.theme["STRIP_BG"]
            return ft.Container(
                expand=True,
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1.2, self.theme["BORDER_COLOR"]),
                border_radius=8,
                padding=ft.padding.symmetric(vertical=9, horizontal=6),
                alignment=ft.alignment.center,
                on_click=on_click,
                content=ft.Row(
                    spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=23,
                            height=23,
                            border_radius=6,
                            bgcolor=badge_bg,
                            alignment=ft.alignment.center,
                            content=ft.Icon(icon_name, size=14, color=icon_color),
                        ),
                        ft.Text(text, color=self.theme["TEXT_DARK"], weight=ft.FontWeight.BOLD, size=11.5),
                    ],
                ),
            )

        primary_order_btn = ft.Container(
            bgcolor=self.theme["ACCENT"],
            border_radius=8,
            padding=ft.padding.symmetric(vertical=10),
            alignment=ft.alignment.center,
            on_click=lambda e: self.show_order_screen(),
            content=ft.Row(
                spacing=6,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.ADD_SHOPPING_CART_ROUNDED, color="white", size=18),
                    ft.Text("Take New Order", color="white", weight=ft.FontWeight.BOLD, size=13),
                ],
            ),
        )

        actions_col = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=2),
            content=ft.Column(
                spacing=6,
                controls=[
                    primary_order_btn,
                    ft.Row(
                        spacing=8,
                        controls=[
                            card_action_btn("Manage Shops", ft.Icons.STORE_ROUNDED, self.theme["SECONDARY"], lambda e: self.show_manage_shops_screen()),
                            card_action_btn("Manage Products", ft.Icons.CATEGORY_ROUNDED, self.theme["PRIMARY"], lambda e: self.show_manage_products_screen()),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            card_action_btn("Godown", ft.Icons.INVENTORY_2_ROUNDED, "#0D9488", lambda e: self.show_summary_screen()),
                            card_action_btn("Daily Note", ft.Icons.NOTE_ADD_ROUNDED, "#D97706", lambda e: self.show_daily_notes_screen()),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            card_action_btn("Monthly Report", ft.Icons.BAR_CHART_ROUNDED, "#7C3AED", lambda e: self.show_monthly_report_screen()),
                            card_action_btn("Due Khata", ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, self.theme["DANGER"], lambda e: self.show_due_khata_screen()),
                        ],
                    ),
                ],
            ),
        )

        self.body_area.controls.extend([hdr, stats_grid, target_card, order_target_card, highlights_card, actions_col])
        self.page.update()


    def _open_month_picker(self, cur_month_str, on_select):
        parts = cur_month_str.split("-")
        y_init = parts[0] if len(parts) == 2 else datetime.now().strftime("%Y")
        m_init = parts[1] if len(parts) == 2 else datetime.now().strftime("%m")

        yr_tf = ft.TextField(label="Year (e.g. 2026)", value=y_init, width=110, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)
        mo_tf = ft.TextField(label="Month (01-12)", value=m_init, width=100, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)

        def pick_this_month(ev):
            dlg.open = False
            self.page.update()
            on_select(datetime.now().strftime("%Y-%m"))

        def pick_last_month(ev):
            first_day = datetime.now().replace(day=1)
            prev_month = (first_day - timedelta(days=1)).strftime("%Y-%m")
            dlg.open = False
            self.page.update()
            on_select(prev_month)

        def apply_month(ev):
            try:
                y = int(yr_tf.value.strip())
                m = int(mo_tf.value.strip())
                chosen = datetime(y, m, 1).strftime("%Y-%m")
                dlg.open = False
                self.page.update()
                on_select(chosen)
            except Exception:
                self.show_snack("সঠিক বছর ও মাস দিন (যেমন 2026 এবং 12)!", is_error=True)

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Select Month", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Row(
                        spacing=6,
                        controls=[
                            ft.Container(
                                expand=True,
                                bgcolor=self.theme["ACCENT"],
                                border_radius=6,
                                padding=ft.padding.symmetric(vertical=9),
                                alignment=ft.alignment.center,
                                on_click=pick_this_month,
                                content=ft.Text("This Month", color="white", size=12, weight=ft.FontWeight.BOLD),
                            ),
                            ft.Container(
                                expand=True,
                                bgcolor=self.theme["SECONDARY"],
                                border_radius=6,
                                padding=ft.padding.symmetric(vertical=9),
                                alignment=ft.alignment.center,
                                on_click=pick_last_month,
                                content=ft.Text("Last Month", color="white", size=12, weight=ft.FontWeight.BOLD),
                            ),
                        ],
                    ),
                    ft.Row(spacing=8, controls=[yr_tf, mo_tf]),
                ],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dlg),
                ft.ElevatedButton("Apply", bgcolor=self.theme["PRIMARY"], color="white", on_click=apply_month),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()


    def show_monthly_report_screen(self, selected_month=None):
        if isinstance(selected_month, str):
            self.report_filter_month = selected_month

        self.clear_body()
        m_prefix = self.report_filter_month

        self.cursor.execute(
            "SELECT SUM(total_price), SUM(quantity), COUNT(DISTINCT shop_name), COUNT(DISTINCT order_date) FROM orders WHERE order_date LIKE ?",
            (f"{m_prefix}%",),
        )
        m_res = self.cursor.fetchone()
        m_raw = m_res[0] or 0.0
        m_qty = m_res[1] or 0
        m_shops = m_res[2] or 0
        m_days = m_res[3] or 0

        self.cursor.execute(
            "SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM orders WHERE order_date LIKE ? GROUP BY order_date, shop_name)",
            (f"{m_prefix}%",),
        )
        m_disc = self.cursor.fetchone()[0] or 0.0
        m_net = max(0.0, m_raw - m_disc)

        self.cursor.execute(
            "SELECT product_name, SUM(quantity) as q, SUM(total_price) FROM orders WHERE order_date LIKE ? GROUP BY product_name ORDER BY q DESC LIMIT 10",
            (f"{m_prefix}%",),
        )
        top_prods = self.cursor.fetchall()

        self.cursor.execute(
            "SELECT shop_name, SUM(total_price) as s FROM orders WHERE order_date LIKE ? GROUP BY shop_name ORDER BY s DESC LIMIT 5",
            (f"{m_prefix}%",),
        )
        top_shops = self.cursor.fetchall()

        def print_monthly(ev=None):
            lines = [
                "================================",
                f"MONTHLY REPORT - {m_prefix}",
                "--------------------------------",
                f"Active Days: {m_days} days",
                f"Shops Covered: {m_shops} shops",
                f"Total Quantity: {m_qty} pcs",
                f"Net Monthly Order: Tk.{m_net:,.0f}",
                "--------------------------------",
                "TOP PRODUCTS:",
            ]
            for pn, pq, pt in top_prods:
                lines.append(f"- {pn}: {pq} pcs (Tk.{pt:,.0f})")
            lines.append("================================\n\n\n")
            self.send_to_bluetooth_printer("\n".join(lines), title="Monthly Report")

        drop_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        month_btn = ft.Container(
            bgcolor=self.theme["BTN_NEUTRAL"],
            padding=ft.padding.symmetric(horizontal=9, vertical=6),
            border_radius=6,
            on_click=lambda e: self._open_month_picker(m_prefix, lambda m: self.show_monthly_report_screen(m)),
            content=ft.Row(
                spacing=4,
                controls=[
                    ft.Icon(ft.Icons.CALENDAR_MONTH, size=14, color=drop_fg),
                    ft.Text(m_prefix, size=12, weight=ft.FontWeight.BOLD, color=drop_fg),
                ],
            ),
        )

        top_nav = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=7),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Monthly Report", size=15, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Row(
                        spacing=4,
                        controls=[
                            month_btn,
                            ft.IconButton(
                                icon=ft.Icons.PRINT,
                                icon_color="white",
                                bgcolor=self.theme["PRIMARY"],
                                icon_size=18,
                                width=34,
                                height=34,
                                on_click=print_monthly,
                            ),
                        ],
                    ),
                ],
            ),
        )


        summary_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=12,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.5, "#7C3AED"),
            border_radius=10,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Net Monthly Order:", size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_MUTED"]),
                            ft.Text(f"৳ {m_net:,.0f}", size=18, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                        ],
                    ),
                    ft.Divider(height=1, color=self.theme["BORDER_COLOR"]),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(f"Active Days: {m_days}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text(f"Shops: {m_shops}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                            ft.Text(f"Total: {m_qty} pcs", size=12, weight=ft.FontWeight.BOLD, color=self.theme["WARNING"]),
                        ],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_nav, summary_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not top_prods:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.BAR_CHART_ROUNDED,
                    f"No Orders in {m_prefix}",
                    "Select another month above or place orders to view monthly analytics.",
                )
            )
            self.page.update()
            return

        sec_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        self.body_area.controls.append(
            ft.Container(
                padding=ft.padding.only(left=15, right=15, top=4),
                content=ft.Text("Top Selling Products (This Month)", size=13, weight=ft.FontWeight.BOLD, color=sec_fg),
            )
        )
        for idx, (pn, pq, pt) in enumerate(top_prods, start=1):
            self.body_area.controls.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=2),
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=6,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(f"{idx}. {pn}", size=12.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                            ft.Text(f"{pq} pcs | ৳{pt:,.0f}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                        ],
                    ),
                )
            )

        self.body_area.controls.append(
            ft.Container(
                padding=ft.padding.only(left=15, right=15, top=8),
                content=ft.Text("Top Shops (This Month)", size=13, weight=ft.FontWeight.BOLD, color=sec_fg),
            )
        )
        for idx, (sn, st) in enumerate(top_shops, start=1):
            self.body_area.controls.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=2),
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=6,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(f"{idx}. {sn}", size=12.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                            ft.Text(f"৳ {st:,.0f}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                        ],
                    ),
                )
            )

        self.page.update()


    def open_due_entry_dialog(self, default_type="DUE", preset_shop="", preset_phone=""):
        self.cursor.execute("SELECT name, phone FROM shops ORDER BY name")
        saved_shops = self.cursor.fetchall()
        shop_phone_map = {r[0]: (r[1] or "") for r in saved_shops}

        entry_type = [default_type]

        shop_tf = ft.TextField(
            label="Shop Name *",
            value=preset_shop,
            text_size=13,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )
        amt_tf = ft.TextField(
            label="Amount (৳) *",
            keyboard_type=ft.KeyboardType.NUMBER,
            text_size=13,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )
        note_tf = ft.TextField(
            label="Note (যেমন: চাল ও তেলের বাকি)",
            text_size=12,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
        )

        quick_shops_row = ft.Row(spacing=5, scroll=ft.ScrollMode.AUTO)
        for sname, sphone in saved_shops[:12]:
            quick_shops_row.controls.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=8, vertical=4),
                    border_radius=12,
                    bgcolor=self.theme["BTN_NEUTRAL"],
                    on_click=lambda e, n=sname: setattr(shop_tf, "value", n) or self.page.update(),
                    content=ft.Text(sname, size=11, color=self.theme["TEXT_DARK"]),
                )
            )


        btn_due = ft.Container(
            expand=True,
            padding=ft.padding.symmetric(vertical=8),
            border_radius=6,
            alignment=ft.alignment.center,
            bgcolor=self.theme["DANGER"] if entry_type[0] == "DUE" else self.theme["BTN_NEUTRAL"],
            content=ft.Text("+ বাকি (Due)", size=12, weight=ft.FontWeight.BOLD, color="white" if entry_type[0] == "DUE" else self.theme["TEXT_DARK"]),
        )
        btn_pay = ft.Container(
            expand=True,
            padding=ft.padding.symmetric(vertical=8),
            border_radius=6,
            alignment=ft.alignment.center,
            bgcolor=self.theme["ACCENT"] if entry_type[0] == "PAY" else self.theme["BTN_NEUTRAL"],
            content=ft.Text("- জমা (Receive)", size=12, weight=ft.FontWeight.BOLD, color="white" if entry_type[0] == "PAY" else self.theme["TEXT_DARK"]),
        )

        def switch_type(new_t):
            entry_type[0] = new_t
            btn_due.bgcolor = self.theme["DANGER"] if new_t == "DUE" else self.theme["BTN_NEUTRAL"]
            btn_due.content.color = "white" if new_t == "DUE" else self.theme["TEXT_DARK"]
            btn_pay.bgcolor = self.theme["ACCENT"] if new_t == "PAY" else self.theme["BTN_NEUTRAL"]
            btn_pay.content.color = "white" if new_t == "PAY" else self.theme["TEXT_DARK"]
            self.page.update()

        btn_due.on_click = lambda e: switch_type("DUE")
        btn_pay.on_click = lambda e: switch_type("PAY")

        def save_entry(ev):
            s_val = shop_tf.value.strip()
            raw_amt = amt_tf.value.strip()
            n_val = note_tf.value.strip()
            if not s_val or not raw_amt:
                self.show_snack("দোকানের নাম ও টাকার পরিমাণ দিন!", is_error=True)
                return
            try:
                val = float(raw_amt)
                if val <= 0:
                    raise ValueError()
            except ValueError:
                self.show_snack("সঠিক টাকার পরিমাণ লিখুন!", is_error=True)
                return

            ph = preset_phone or shop_phone_map.get(s_val, "")
            stamp = datetime.now().strftime("%Y-%m-%d %I:%M %p")
            self.cursor.execute(
                "INSERT INTO due_ledger (shop_name, shop_phone, entry_type, amount, note, entry_date) VALUES (?, ?, ?, ?, ?, ?)",
                (s_val, ph, entry_type[0], val, n_val, stamp),
            )
            self.conn.commit()
            dlg.open = False
            self.page.update()
            self.show_snack("বাকি খাতায় হিসাব সেভ হয়েছে!")
            self.show_due_khata_screen()

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("বাকি / জমা এন্ট্রি", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                width=290,
                spacing=8,
                controls=[
                    ft.Row(spacing=6, controls=[btn_due, btn_pay]),
                    shop_tf,
                    quick_shops_row if saved_shops else ft.Container(),
                    amt_tf,
                    note_tf,
                ],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dlg),
                ft.ElevatedButton("Save", bgcolor=self.theme["PRIMARY"], color="white", on_click=save_entry),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()


    def show_shop_due_history(self, shop_name, shop_phone=""):
        self.clear_body()
        self.cursor.execute(
            "SELECT id, entry_type, amount, note, entry_date FROM due_ledger WHERE shop_name=? ORDER BY id DESC",
            (shop_name,),
        )
        entries = self.cursor.fetchall()
        tot_due = sum(r[2] for r in entries if r[1] == "DUE")
        tot_pay = sum(r[2] for r in entries if r[1] == "PAY")
        net_due = max(0.0, tot_due - tot_pay)

        def print_due_statement(ev=None):
            lines = [
                "================================",
                "DUE KHATA STATEMENT",
                f"Shop: {shop_name}",
                f"Phone: {shop_phone or 'N/A'}",
                "--------------------------------",
            ]
            for _, etype, amt, note, edate in entries:
                sign = "+DUE" if etype == "DUE" else "-PAID"
                n_str = f" ({note})" if note else ""
                lines.append(f"{edate[:10]} | {sign}: Tk.{amt:,.0f}{n_str}")
            lines.append("--------------------------------")
            lines.append(f"Total Due: Tk.{tot_due:,.0f}")
            lines.append(f"Total Paid: Tk.{tot_pay:,.0f}")
            lines.append(f"NET DUE BALANCE: Tk.{net_due:,.0f}")
            lines.append("================================\n\n\n")
            self.send_to_bluetooth_printer("\n".join(lines), title="Due Statement")

        top_bar = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_due_khata_screen),
                    ft.Text(shop_name, size=15, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.CALL,
                                icon_color="white",
                                bgcolor=self.theme["ACCENT"],
                                icon_size=17,
                                width=34,
                                height=34,
                                on_click=lambda e: self._call_shop(shop_phone),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.PRINT,
                                icon_color="white",
                                bgcolor=self.theme["PRIMARY"],
                                icon_size=17,
                                width=34,
                                height=34,
                                on_click=print_due_statement,
                            ),
                        ],
                    ),
                ],
            ),
        )


        bal_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=10,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.5, self.theme["DANGER"]),
            border_radius=8,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Text(f"মোট বাকি: ৳{tot_due:,.0f} | জমা: ৳{tot_pay:,.0f}", size=11, color=self.theme["TEXT_MUTED"]),
                            ft.Text(f"বর্তমান নিট বাকি: ৳ {net_due:,.0f}", size=14, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"]),
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.Container(
                                bgcolor=self.theme["DANGER"],
                                border_radius=6,
                                padding=ft.padding.symmetric(horizontal=9, vertical=7),
                                on_click=lambda e: self.open_due_entry_dialog("DUE", shop_name, shop_phone),
                                content=ft.Text("+ বাকি", color="white", size=11.5, weight=ft.FontWeight.BOLD),
                            ),
                            ft.Container(
                                bgcolor=self.theme["ACCENT"],
                                border_radius=6,
                                padding=ft.padding.symmetric(horizontal=9, vertical=7),
                                on_click=lambda e: self.open_due_entry_dialog("PAY", shop_name, shop_phone),
                                content=ft.Text("- জমা", color="white", size=11.5, weight=ft.FontWeight.BOLD),
                            ),
                        ],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_bar, bal_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        for did, etype, amt, note, edate in entries:
            is_due = etype == "DUE"
            badge_col = self.theme["DANGER"] if is_due else self.theme["ACCENT"]
            label_txt = "বাকি (Due)" if is_due else "জমা (Received)"
            self.body_area.controls.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=6,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(f"{label_txt}: ৳ {amt:,.0f}", size=13, weight=ft.FontWeight.BOLD, color=badge_col),
                                    ft.Text(f"{edate} {('• ' + note) if note else ''}", size=11, color=self.theme["TEXT_MUTED"]),
                                ],
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE,
                                icon_color="white",
                                bgcolor=self.theme["DANGER"],
                                icon_size=15,
                                width=30,
                                height=30,
                                on_click=lambda e, i=did, s=shop_name, p=shop_phone: self.delete_due_entry(i, s, p),
                            ),
                        ],
                    ),
                )
            )
        self.page.update()

    def delete_due_entry(self, did, shop_name, shop_phone):
        def do_del():
            self.cursor.execute("DELETE FROM due_ledger WHERE id=?", (did,))
            self.conn.commit()
            self.show_shop_due_history(shop_name, shop_phone)

        self.show_confirm_dialog("Confirm Delete", "এই বাকি/জমা এন্ট্রিটি মুছে ফেলবেন?", do_del)


    def show_due_khata_screen(self, e=None):
        self.clear_body()

        self.cursor.execute("""
            SELECT
                shop_name,
                MAX(COALESCE(shop_phone, '')),
                SUM(CASE WHEN entry_type='DUE' THEN amount ELSE 0 END) as tot_due,
                SUM(CASE WHEN entry_type='PAY' THEN amount ELSE 0 END) as tot_pay
            FROM due_ledger
            GROUP BY shop_name
            ORDER BY (tot_due - tot_pay) DESC, shop_name ASC
        """)
        shop_rows = self.cursor.fetchall()

        total_market_due = sum(max(0.0, (r[2] or 0.0) - (r[3] or 0.0)) for r in shop_rows)
        active_due_shops = sum(1 for r in shop_rows if ((r[2] or 0.0) - (r[3] or 0.0)) > 0)

        add_due_btn = ft.Container(
            bgcolor=self.theme["DANGER"],
            border_radius=8,
            padding=ft.padding.symmetric(horizontal=10, vertical=7),
            on_click=lambda e: self.open_due_entry_dialog("DUE"),
            content=ft.Text("+ বাকি / জমা", color="white", size=12, weight=ft.FontWeight.BOLD),
        )

        top_nav = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=7),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text(
                        "Due Khata",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=self.theme["TEXT_DARK"],
                        expand=True,
                    ),
                    add_due_btn,
                ],
            ),
        )

        summary_strip = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=3),
            padding=ft.padding.symmetric(horizontal=14, vertical=10),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.5, self.theme["DANGER"]),
            border_radius=8,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=1,
                        controls=[
                            ft.Text("মোট মার্কেট পাওনা (Total Due)", size=11, color=self.theme["TEXT_MUTED"]),
                            ft.Text(f"৳ {total_market_due:,.0f}", size=18, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"]),
                        ],
                    ),
                    ft.Text(f"{active_due_shops} টি দোকানে বাকি", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_nav, summary_strip, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])


        if not shop_rows:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED,
                    "বাকি খাতায় কোনো হিসাব নেই",
                    "উপরের '+ বাকি / জমা' বাটনে চেপে দোকানের বাকি বা জমা এন্ট্রি দিন।",
                )
            )
            self.page.update()
            return

        for sname, sphone, t_due, t_pay in shop_rows:
            bal = max(0.0, (t_due or 0.0) - (t_pay or 0.0))
            bal_color = self.theme["DANGER"] if bal > 0 else self.theme["ACCENT"]
            self.body_area.controls.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=10, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=8,
                    on_click=lambda e, n=sname, p=sphone: self.show_shop_due_history(n, p),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self._shop_avatar(sname, size=34),
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    ft.Text(sname, size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                    ft.Text(f"বাকি: ৳{bal:,.0f}" if bal > 0 else "পরিশোধিত (Paid)", size=12, weight=ft.FontWeight.BOLD, color=bal_color),
                                ],
                            ),
                            ft.Row(
                                spacing=4,
                                controls=[
                                    ft.Container(
                                        padding=ft.padding.symmetric(horizontal=9, vertical=6),
                                        border_radius=6,
                                        bgcolor=self.theme["ACCENT"],
                                        on_click=lambda e, n=sname, p=sphone: self.open_due_entry_dialog("PAY", n, p),
                                        content=ft.Text("জমা", color="white", size=11, weight=ft.FontWeight.BOLD),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.CALL,
                                        icon_color="white",
                                        bgcolor=self.theme["SECONDARY"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, p=sphone: self._call_shop(p),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
            )

        self.page.update()


    def open_view_note_dialog(self, nid, title, content, ndate):
        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        def go_edit(ev):
            dlg.open = False
            self.page.update()
            self.open_edit_note_dialog(nid, title, content)

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Column(
                spacing=2,
                tight=True,
                controls=[
                    ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Text(ndate, size=11, color=self.theme["TEXT_MUTED"]),
                ],
            ),
            content=ft.Container(
                width=290,
                padding=10,
                bgcolor=self.theme["BG_COLOR"],
                border_radius=6,
                content=ft.Column(
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.Text(content, size=13, color=self.theme["TEXT_DARK"], selectable=True),
                    ],
                ),
            ),
            actions=[
                ft.ElevatedButton("Edit", bgcolor=self.theme["SECONDARY"], color="white", on_click=go_edit),
                ft.ElevatedButton("Close", bgcolor=self.theme["PRIMARY"], color="white", on_click=close_dlg),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def open_edit_note_dialog(self, nid, cur_title, cur_content):
        e_title = ft.TextField(label="নোটের শিরোনাম", value=cur_title, text_size=14)
        e_content = ft.TextField(
            label="বিস্তারিত নোট",
            value=cur_content,
            multiline=True,
            min_lines=4,
            max_lines=8,
            text_size=13,
        )

        def save_changes(ev):
            n_title = e_title.value.strip()
            n_content = e_content.value.strip()
            if not n_title or not n_content:
                self.show_snack("শিরোনাম ও নোট উভয়ই লিখুন!", is_error=True)
                return
            self.cursor.execute(
                "UPDATE daily_notes SET title=?, content=? WHERE id=?",
                (n_title, n_content, nid),
            )
            self.conn.commit()
            dlg.open = False
            self.page.update()
            self.show_snack("নোট আপডেট হয়েছে!")
            self.show_daily_notes_screen()

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("নোট এডিট করুন", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                width=290,
                spacing=10,
                controls=[e_title, e_content],
            ),
            actions=[
                ft.TextButton("বাতিল", on_click=close_dlg),
                ft.ElevatedButton("আপডেট", bgcolor=self.theme["ACCENT"], color="white", on_click=save_changes),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()


    def show_daily_notes_screen(self, e=None):
        self.clear_body()

        top_nav = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Daily Note", size=17, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                ],
            ),
        )

        n_title = ft.TextField(
            label="শিরোনাম (যেমন: আজকের বাজার)",
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            text_size=13,
        )
        n_content = ft.TextField(
            label="প্রয়োজনীয় নোট লিখুন...",
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            multiline=True,
            min_lines=3,
            max_lines=6,
            text_size=13,
        )

        def save_note(ev):
            title_val = n_title.value.strip()
            content_val = n_content.value.strip()
            if not title_val and not content_val:
                self.show_snack("দয়া করে নোট লিখুন!", is_error=True)
                return
            if not title_val:
                title_val = "Daily Note"
            stamp = datetime.now().strftime("%Y-%m-%d %I:%M %p")
            self.cursor.execute(
                "INSERT INTO daily_notes (title, content, note_date) VALUES (?, ?, ?)",
                (title_val, content_val, stamp),
            )
            self.conn.commit()
            self.show_snack("নোট সেভ হয়েছে!")
            self.show_daily_notes_screen()

        form_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=12,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=8,
                controls=[
                    n_title,
                    n_content,
                    ft.ElevatedButton(
                        "Save Note",
                        bgcolor=self.theme["ACCENT"],
                        color="white",
                        width=400,
                        on_click=save_note,
                    ),
                ],
            ),
        )

        self.cursor.execute("SELECT id, title, content, note_date FROM daily_notes ORDER BY id DESC")
        saved_notes = self.cursor.fetchall()

        list_hdr = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Saved Notes (Tap title to open)", size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Text(f"{len(saved_notes)} Notes", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_nav, form_card, list_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not saved_notes:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.NOTE_ADD_ROUNDED,
                    "এখনো কোনো নোট সেভ করা হয়নি",
                    "উপরের ঘরে আজকের জরুরি হিসাব, বাকি বা বাজারের নোট লিখে সেভ করুন",
                )
            )
        else:
            note_title_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
            for nid, title, content, ndate in saved_notes:
                card = ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=8,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Container(
                                expand=True,
                                on_click=lambda e, i=nid, t=title, c=content, d=ndate: self.open_view_note_dialog(i, t, c, d),
                                content=ft.Column(
                                    spacing=2,
                                    controls=[
                                        ft.Text(title, size=14, weight=ft.FontWeight.BOLD, color=note_title_fg),
                                        ft.Text(ndate, size=10, color=self.theme["TEXT_MUTED"]),
                                    ],
                                ),
                            ),
                            ft.Row(
                                spacing=4,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT,
                                        icon_color="white",
                                        bgcolor=self.theme["SECONDARY"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, i=nid, t=title, c=content: self.open_edit_note_dialog(i, t, c),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE,
                                        icon_color="white",
                                        bgcolor=self.theme["DANGER"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, i=nid: self.delete_daily_note(i),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
                self.body_area.controls.append(card)

        self.page.update()

    def delete_daily_note(self, nid):
        def do_del():
            self.cursor.execute("DELETE FROM daily_notes WHERE id=?", (nid,))
            self.conn.commit()
            self.show_snack("নোট মুছে ফেলা হয়েছে!")
            self.show_daily_notes_screen()

        self.show_confirm_dialog("নোট ডিলিট", "আপনি কি এই নোটটি মুছে ফেলতে চান?", do_del)


    def open_edit_shop_dialog(self, sid, cur_name, cur_phone, cur_addr, cur_area=""):
        e_name = ft.TextField(label="Shop Name *", value=cur_name, text_size=14)
        e_phone = ft.TextField(label="Phone Number", value=cur_phone or "", text_size=14)
        e_area = ft.TextField(label="Area / Market (e.g. Bazar)", value=cur_area or "", text_size=14)
        e_addr = ft.TextField(label="Shop Address", value=cur_addr or "", text_size=14)

        def save_changes(ev):
            n_name = e_name.value.strip()
            n_phone = e_phone.value.strip()
            n_area = e_area.value.strip()
            n_addr = e_addr.value.strip()
            if not n_name:
                self.show_snack("Please enter Shop Name!", is_error=True)
                return
            try:
                self.cursor.execute(
                    "UPDATE shops SET name=?, phone=?, address=?, area=? WHERE id=?",
                    (n_name, n_phone, n_addr, n_area, sid),
                )
                self.conn.commit()
                dlg.open = False
                self.page.update()
                self.show_snack("Shop updated successfully!")
                self.show_manage_shops_screen()
            except sqlite3.IntegrityError:
                self.show_snack("This shop name already exists!", is_error=True)

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Edit Shop", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[e_name, e_phone, e_area, e_addr],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dlg),
                ft.ElevatedButton("Update", bgcolor=self.theme["ACCENT"], color="white", on_click=save_changes),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()


    def show_manage_shops_screen(self, e=None):
        self.clear_body()

        top_nav = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Manage Shops", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                ],
            ),
        )

        s_name = ft.TextField(label="Shop Name *", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        s_phone = ft.TextField(label="Phone Number", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=13, height=38, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        s_area = ft.TextField(label="Area / Route", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=13, height=38, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        s_addr = ft.TextField(label="Shop Address", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))

        def save_shop(ev):
            name = s_name.value.strip()
            phone = s_phone.value.strip()
            area = s_area.value.strip()
            addr = s_addr.value.strip()
            if not name:
                self.show_snack("Please enter Shop Name!", is_error=True)
                return
            try:
                self.cursor.execute(
                    "INSERT INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)",
                    (name, phone, addr, area),
                )
                self.conn.commit()
                self.show_snack("Shop saved successfully!")
                self.show_manage_shops_screen()
            except sqlite3.IntegrityError:
                self.show_snack("This shop name already exists!", is_error=True)

        form_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=10,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=6,
                controls=[
                    s_name,
                    ft.Row(spacing=6, controls=[s_phone, s_area]),
                    s_addr,
                    ft.ElevatedButton(
                        "Save Shop",
                        bgcolor=self.theme["ACCENT"],
                        color="white",
                        width=400,
                        on_click=save_shop,
                    ),
                ],
            ),
        )

        self.cursor.execute("SELECT id, name, phone, address, area FROM shops ORDER BY name")
        all_saved_shops = self.cursor.fetchall()

        areas = sorted(list({(r[4] or "").strip() for r in all_saved_shops if (r[4] or "").strip()}))
        if self.selected_area_filter != "All" and self.selected_area_filter not in areas:
            self.selected_area_filter = "All"

        filtered_shops = [
            s for s in all_saved_shops
            if self.selected_area_filter == "All" or (s[4] or "").strip() == self.selected_area_filter
        ]

        area_chips_row = ft.Row(spacing=6, scroll=ft.ScrollMode.AUTO)
        if areas:
            for ar in ["All"] + areas:
                is_sel = ar == self.selected_area_filter
                area_chips_row.controls.append(
                    ft.Container(
                        padding=ft.padding.symmetric(horizontal=10, vertical=5),
                        border_radius=14,
                        bgcolor=self.theme["SECONDARY"] if is_sel else self.theme["BTN_NEUTRAL"],
                        on_click=lambda e, a=ar: self._filter_shops_by_area(a),
                        content=ft.Text(
                            ar,
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color="white" if is_sel else self.theme["TEXT_DARK"],
                        ),
                    )
                )

        list_hdr = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=4),
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Saved Shops List", size=14, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text(f"{len(filtered_shops)} Shops", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                        ],
                    ),
                    area_chips_row if areas else ft.Container(),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_nav, form_card, list_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not filtered_shops:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.STOREFRONT_ROUNDED,
                    "No Saved Shops Yet",
                    "Add shop name, phone and area above to build your route list.",
                )
            )
        else:
            for sid, name, phone, addr, area in filtered_shops:
                area_tag = f"[{area}] " if area and area.strip() else ""
                row = ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=10, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=8,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self._shop_avatar(name, size=34),
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                    ft.Text(f"{area_tag}{phone or 'No phone'} | {addr or 'No address'}", size=11, color=self.theme["TEXT_MUTED"]),
                                ],
                            ),
                            ft.Row(
                                spacing=3,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.CALL,
                                        icon_color="white",
                                        bgcolor=self.theme["ACCENT"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        tooltip="Call Shop",
                                        on_click=lambda e, p=phone: self._call_shop(p),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT,
                                        icon_color="white",
                                        bgcolor=self.theme["SECONDARY"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, i=sid, n=name, p=phone, a=addr, ar=area or "": self.open_edit_shop_dialog(i, n, p, a, ar),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE,
                                        icon_color="white",
                                        bgcolor=self.theme["DANGER"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, i=sid: self.delete_shop(i),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
                self.body_area.controls.append(row)

        self.page.update()

    def _filter_shops_by_area(self, area_name):
        self.selected_area_filter = area_name
        self.show_manage_shops_screen()

    def delete_shop(self, sid):
        def do_del():
            self.cursor.execute("DELETE FROM shops WHERE id=?", (sid,))
            self.conn.commit()
            self.show_manage_shops_screen()

        self.show_confirm_dialog("Confirm Delete", "Delete this saved shop?", do_del)


    def open_edit_product_dialog(self, pid, cur_name, cur_price, cur_cat):
        e_name = ft.TextField(label="Product Name", value=cur_name, text_size=14)
        e_price = ft.TextField(label="Price (৳)", value=str(cur_price), keyboard_type=ft.KeyboardType.NUMBER, text_size=14)
        e_cat = ft.TextField(label="Category Name", value=cur_cat, text_size=14)

        def save_changes(ev):
            n_name = e_name.value.strip()
            n_price = e_price.value.strip()
            n_cat = e_cat.value.strip()
            if not n_name or not n_price or not n_cat:
                self.show_snack("Please fill all fields!", is_error=True)
                return
            try:
                val = float(n_price)
            except ValueError:
                self.show_snack("Price must be a valid number!", is_error=True)
                return

            self.cursor.execute(
                "UPDATE products SET name=?, price=?, category=? WHERE id=?",
                (n_name, val, n_cat, pid),
            )
            self.conn.commit()
            dlg.open = False
            self.page.update()
            self.show_snack("Product updated successfully!")
            self.show_manage_products_screen()

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Edit Product", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[e_name, e_price, e_cat],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dlg),
                ft.ElevatedButton("Update", bgcolor=self.theme["ACCENT"], color="white", on_click=save_changes),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def show_manage_products_screen(self, e=None):
        self.clear_body()

        top_nav = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Add New Product", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                ],
            ),
        )

        p_name = ft.TextField(label="Product Name", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        p_price = ft.TextField(label="Price (৳)", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], keyboard_type=ft.KeyboardType.NUMBER, text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        p_cat = ft.TextField(label="Category Name", bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))

        def save_prod(ev):
            name, price, cat = p_name.value.strip(), p_price.value.strip(), p_cat.value.strip()
            if not name or not price or not cat:
                self.show_snack("Please fill all fields!", is_error=True)
                return
            try:
                val = float(price)
            except ValueError:
                self.show_snack("Price must be a valid number!", is_error=True)
                return
            self.cursor.execute("INSERT INTO products (name, price, category) VALUES (?, ?, ?)", (name, val, cat))
            self.conn.commit()
            self.show_snack("Product added!")
            self.show_manage_products_screen()

        form_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=10,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=6,
                controls=[
                    p_name,
                    p_price,
                    p_cat,
                    ft.ElevatedButton(
                        "Save Product",
                        bgcolor=self.theme["ACCENT"],
                        color="white",
                        width=400,
                        on_click=save_prod,
                    ),
                ],
            ),
        )

        self.cursor.execute("SELECT id, name, price, category FROM products ORDER BY category, name")
        all_prods = self.cursor.fetchall()

        list_hdr = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Existing Products", size=14, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Text(f"{len(all_prods)} Items", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_nav, form_card, list_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not all_prods:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.INVENTORY_2_ROUNDED,
                    "No Products Found",
                    "Add your products with price and category above.",
                )
            )
        else:
            for pid, name, price, cat in all_prods:
                row = ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=10, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=6,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                    ft.Text(f"{cat} | ৳{price:,.0f}", size=11, color=self.theme["TEXT_MUTED"]),
                                ],
                            ),
                            ft.Row(
                                spacing=4,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT,
                                        icon_color="white",
                                        bgcolor=self.theme["SECONDARY"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, i=pid, n=name, p=price, c=cat: self.open_edit_product_dialog(i, n, p, c),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE,
                                        icon_color="white",
                                        bgcolor=self.theme["DANGER"],
                                        icon_size=15,
                                        width=30,
                                        height=30,
                                        on_click=lambda e, i=pid: self.delete_product(i),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
                self.body_area.controls.append(row)

        self.page.update()

    def delete_product(self, pid):
        def do_del():
            self.cursor.execute("DELETE FROM products WHERE id=?", (pid,))
            self.conn.commit()
            self.show_manage_products_screen()

        self.show_confirm_dialog("Confirm Delete", "Delete this product?", do_del)


    def _open_shop_selector_dialog(self, e=None):
        self.cursor.execute("SELECT name, phone, address, area FROM shops ORDER BY name")
        all_shops = self.cursor.fetchall()
        if not all_shops:
            self.show_info_dialog("No Saved Shops", "Add shops from Home -> Manage Shops first!")
            return

        areas = sorted(list({(r[3] or "").strip() for r in all_shops if (r[3] or "").strip()}))
        active_area = ["All"]
        search_val = [""]

        list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, height=230)
        area_row = ft.Row(spacing=5, scroll=ft.ScrollMode.AUTO)

        def rebuild_area_chips():
            area_row.controls.clear()
            if not areas:
                return
            for ar in ["All"] + areas:
                sel = ar == active_area[0]
                area_row.controls.append(
                    ft.Container(
                        padding=ft.padding.symmetric(horizontal=9, vertical=4),
                        border_radius=12,
                        bgcolor=self.theme["SECONDARY"] if sel else self.theme["BTN_NEUTRAL"],
                        on_click=lambda ev, a=ar: pick_area(a),
                        content=ft.Text(
                            ar,
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color="white" if sel else self.theme["TEXT_DARK"],
                        ),
                    )
                )

        def pick_area(ar):
            active_area[0] = ar
            rebuild_area_chips()
            refresh_shops()

        def refresh_shops():
            q = search_val[0].strip().lower()
            list_col.controls.clear()
            for sname, sphone, saddr, sarea in all_shops:
                if active_area[0] != "All" and (sarea or "").strip() != active_area[0]:
                    continue
                if q in sname.lower() or q in (sphone or "").lower() or q in (sarea or "").lower():
                    tag = f"[{sarea}] " if sarea and sarea.strip() else ""
                    list_col.controls.append(
                        ft.Container(
                            padding=8,
                            bgcolor=self.theme["BG_COLOR"],
                            border_radius=6,
                            on_click=lambda ev, n=sname, p=sphone or "", a=saddr or "": select_shop(n, p, a),
                            content=ft.Row(
                                spacing=8,
                                controls=[
                                    self._shop_avatar(sname, size=28),
                                    ft.Text(f"{sname} {tag}({saddr or 'No Addr'})", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                                ],
                            ),
                        )
                    )
            self.page.update()

        def select_shop(n, p, a):
            dlg.open = False
            self.shop_name = n
            self.shop_phone = p
            self.shop_address = a
            self.show_order_screen()

        def on_search_change(ev):
            search_val[0] = ev.control.value
            refresh_shops()

        search_tf = ft.TextField(
            hint_text="Search shop, phone or area...",
            text_size=13,
            on_change=on_search_change,
        )

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        rebuild_area_chips()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Select Saved Shop", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                width=285,
                spacing=6,
                controls=[search_tf, area_row, list_col],
            ),
            actions=[ft.TextButton("Close", on_click=close_dlg)],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        refresh_shops()

    def set_cart_exact_qty(self, name, price, new_qty, refresh_ui=False):
        if new_qty <= 0:
            self.cart = [item for item in self.cart if item["name"] != name]
        else:
            found = False
            for item in self.cart:
                if item["name"] == name:
                    item["qty"] = new_qty
                    item["total"] = new_qty * price
                    found = True
                    break
            if not found:
                self.cart.append({"name": name, "price": price, "qty": new_qty, "total": new_qty * price})

        if refresh_ui:
            self.show_order_screen()



    def show_order_screen(self, e=None):
        self.clear_body()
        self.update_nav_bar("Order")

        suggest_col = ft.Column(spacing=2)

        def on_name_change(ev):
            self.shop_name = ev.control.value
            typed = self.shop_name.strip()
            suggest_col.controls.clear()
            if typed:
                self.cursor.execute(
                    "SELECT name, phone, address FROM shops WHERE name LIKE ? ORDER BY name LIMIT 4",
                    (f"%{typed}%",),
                )
                matches = self.cursor.fetchall()
                for m_name, m_phone, m_addr in matches:
                    suggest_col.controls.append(
                        ft.Container(
                            padding=6,
                            bgcolor=self.theme["STRIP_BG"],
                            border_radius=4,
                            on_click=lambda e, n=m_name, p=m_phone or "", a=m_addr or "": fill_suggestion(n, p, a),
                            content=ft.Text(
                                f"→ {m_name} ({m_addr or 'No Addr'})",
                                size=11,
                                weight=ft.FontWeight.BOLD,
                                color="white" if self.is_dark_mode else self.theme["PRIMARY"],
                            ),
                        )
                    )
            self.page.update()

        def fill_suggestion(n, p, a):
            self.shop_name = n
            self.shop_phone = p
            self.shop_address = a
            self.show_order_screen()

        tf_name = ft.TextField(
            label="Shop Name *",
            value=self.shop_name,
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            text_size=13,
            height=40,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
            expand=True,
            on_change=on_name_change,
        )

        btn_pick_shop = ft.IconButton(
            icon=ft.Icons.ARROW_DROP_DOWN_CIRCLE,
            icon_color=self.theme["SECONDARY"],
            icon_size=26,
            tooltip="Select Saved Shop",
            on_click=self._open_shop_selector_dialog,
        )

        tf_phone = ft.TextField(
            label="Phone Number",
            value=self.shop_phone,
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            text_size=12,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
            expand=True,
            on_change=lambda ev: setattr(self, "shop_phone", ev.control.value),
        )

        tf_addr = ft.TextField(
            label="Shop Address",
            value=self.shop_address,
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            text_size=12,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
            expand=True,
            on_change=lambda ev: setattr(self, "shop_address", ev.control.value),
        )

        shop_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=14, vertical=4),
            padding=8,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=8,
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Row(spacing=4, controls=[tf_name, btn_pick_shop]),
                    suggest_col,
                    ft.Row(spacing=6, controls=[tf_phone, tf_addr]),
                ],
            ),
        )



        search_results_col = ft.Column(spacing=4)

        def on_product_search(ev):
            q = ev.control.value.strip()
            search_results_col.controls.clear()
            if not q:
                self.page.update()
                return

            self.cursor.execute(
                "SELECT id, name, price, category FROM products WHERE name LIKE ? OR category LIKE ? ORDER BY name LIMIT 6",
                (f"%{q}%", f"%{q}%"),
            )
            found_prods = self.cursor.fetchall()

            if not found_prods:
                search_results_col.controls.append(
                    ft.Text("No product found.", size=11, color=self.theme["TEXT_MUTED"])
                )
                self.page.update()
                return

            for pid, pname, pprice, pcat in found_prods:
                cur_q = next((i["qty"] for i in self.cart if i["name"] == pname), 0)
                is_selected = cur_q > 0
                q_tf = ft.TextField(
                    value=str(cur_q),
                    width=46,
                    height=32,
                    text_size=13,
                    text_align=ft.TextAlign.CENTER,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    content_padding=ft.padding.symmetric(horizontal=2, vertical=2),
                    bgcolor=self.theme["ENTRY_BG"],
                    border_color=self.theme["ACCENT"] if is_selected else self.theme["BORDER_COLOR"],
                )

                def make_search_handlers(pr_name, pr_price, tf_ctrl):
                    def on_minus(e):
                        try:
                            val = int(tf_ctrl.value.strip() or "0")
                        except ValueError:
                            val = 0
                        new_v = max(0, val - 1)
                        self.set_cart_exact_qty(pr_name, pr_price, new_v, refresh_ui=True)

                    def on_plus(e):
                        try:
                            val = int(tf_ctrl.value.strip() or "0")
                        except ValueError:
                            val = 0
                        new_v = val + 1
                        self.set_cart_exact_qty(pr_name, pr_price, new_v, refresh_ui=True)

                    def on_type(e):
                        raw = tf_ctrl.value.strip()
                        if raw == "":
                            self.set_cart_exact_qty(pr_name, pr_price, 0, refresh_ui=False)
                            self.refresh_cart_only()
                            return
                        try:
                            new_v = max(0, int(raw))
                        except ValueError:
                            new_v = 0
                        self.set_cart_exact_qty(pr_name, pr_price, new_v, refresh_ui=False)
                        self.refresh_cart_only()

                    return on_minus, on_plus, on_type

                m_fn, p_fn, t_fn = make_search_handlers(pname, pprice, q_tf)
                q_tf.on_change = t_fn

                search_results_col.controls.append(
                    ft.Container(
                        padding=ft.padding.symmetric(horizontal=8, vertical=5),
                        bgcolor=self.theme["HIGHLIGHT_BG"] if is_selected else self.theme["CARD_BG"],
                        border=ft.border.all(1.5 if is_selected else 1, self.theme["ACCENT"] if is_selected else self.theme["SECONDARY"]),
                        border_radius=6,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    spacing=1,
                                    expand=True,
                                    controls=[
                                        ft.Text(pname, size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                        ft.Text(f"{pcat} | ৳{pprice:,.0f}", size=10, color=self.theme["TEXT_MUTED"]),
                                    ],
                                ),
                                ft.Row(
                                    spacing=3,
                                    controls=[
                                        ft.IconButton(icon=ft.Icons.REMOVE, icon_size=15, width=28, height=28, bgcolor=self.theme["BTN_NEUTRAL"], on_click=m_fn),
                                        q_tf,
                                        ft.IconButton(icon=ft.Icons.ADD, icon_size=15, width=28, height=28, bgcolor=self.theme["BTN_NEUTRAL"], on_click=p_fn),
                                    ],
                                ),
                            ],
                        ),
                    )
                )
            self.page.update()

        prod_search_tf = ft.TextField(
            hint_text="Quick Search Product (e.g. Oil, Rice)...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["SECONDARY"],
            text_size=13,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=4),
            on_change=on_product_search,
        )

        search_box_wrap = ft.Container(
            padding=ft.padding.symmetric(horizontal=14, vertical=2),
            content=ft.Column(spacing=4, controls=[prod_search_tf, search_results_col]),
        )

        cat_lbl_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        cat_hdr = ft.Container(
            padding=ft.padding.symmetric(horizontal=14, vertical=3),
            content=ft.Text("Or Select Category", size=13, weight=ft.FontWeight.BOLD, color=cat_lbl_fg),
        )

        self.cursor.execute("SELECT DISTINCT category FROM products ORDER BY category")
        categories = [r[0] for r in self.cursor.fetchall()]

        cat_btn_fg = "#60A5FA" if self.is_dark_mode else self.theme["SECONDARY"]
        cat_rows = []
        for i in range(0, len(categories), 2):
            row_btns = []
            for c_name in categories[i : i + 2]:
                row_btns.append(
                    ft.Container(
                        expand=True,
                        padding=8,
                        bgcolor=self.theme["CARD_BG"],
                        border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                        border_radius=6,
                        alignment=ft.alignment.center,
                        on_click=lambda ev, c=c_name: self.show_category_products_page(c),
                        content=ft.Text(c_name, size=12, weight=ft.FontWeight.BOLD, color=cat_btn_fg),
                    )
                )
            cat_rows.append(ft.Row(spacing=6, controls=row_btns))

        cat_grid = ft.Container(
            padding=ft.padding.symmetric(horizontal=14, vertical=2),
            content=ft.Column(spacing=5, controls=cat_rows),
        )

        self.frozen_top.controls.extend([shop_card, search_box_wrap, cat_hdr, cat_grid, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        self.render_cart_section()
        self.page.update()



    def show_category_products_page(self, category_name):
        self.clear_body()

        cart_count = sum(item["qty"] for item in self.cart)
        top_cart_txt = ft.Text(f"Cart: {cart_count} pcs", size=14, weight=ft.FontWeight.BOLD, color="white")

        top_bar = ft.Container(
            bgcolor=self.theme["SECONDARY"],
            padding=ft.padding.symmetric(horizontal=14, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_order_screen, bg="white", fg="#1E3A8A"),
                    top_cart_txt,
                ],
            ),
        )

        cat_hdr = ft.Container(
            padding=ft.padding.symmetric(horizontal=14, vertical=8),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Text(f"Category: {category_name}", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text("Green cards are added to cart", size=11, color=self.theme["TEXT_MUTED"]),
                        ],
                    ),
                    ft.ElevatedButton(
                        "Done ✓",
                        bgcolor=self.theme["PRIMARY"],
                        color="white",
                        on_click=self.show_order_screen,
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_bar, cat_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        self.cursor.execute("SELECT id, name, price FROM products WHERE category=? ORDER BY name", (category_name,))
        products = self.cursor.fetchall()

        for pid, name, price in products:
            current_qty = next((item["qty"] for item in self.cart if item["name"] == name), 0)
            is_sel = current_qty > 0

            qty_tf = ft.TextField(
                value=str(current_qty),
                width=50,
                height=34,
                text_size=14,
                text_align=ft.TextAlign.CENTER,
                keyboard_type=ft.KeyboardType.NUMBER,
                content_padding=ft.padding.symmetric(horizontal=2, vertical=2),
                bgcolor=self.theme["ENTRY_BG"],
                border_color=self.theme["ACCENT"] if is_sel else self.theme["BORDER_COLOR"],
            )

            card_box = ft.Container(
                margin=ft.margin.symmetric(horizontal=14, vertical=3),
                padding=10,
                bgcolor=self.theme["HIGHLIGHT_BG"] if is_sel else self.theme["CARD_BG"],
                border=ft.border.all(1.5 if is_sel else 1, self.theme["ACCENT"] if is_sel else self.theme["BORDER_COLOR"]),
                border_radius=6,
            )

            def make_handlers(p_name, p_price, q_control, c_box):
                def apply_highlight(val):
                    sel = val > 0
                    c_box.bgcolor = self.theme["HIGHLIGHT_BG"] if sel else self.theme["CARD_BG"]
                    c_box.border = ft.border.all(1.5 if sel else 1, self.theme["ACCENT"] if sel else self.theme["BORDER_COLOR"])
                    q_control.border_color = self.theme["ACCENT"] if sel else self.theme["BORDER_COLOR"]

                def on_minus(e):
                    try:
                        cur = int(q_control.value.strip() or "0")
                    except ValueError:
                        cur = 0
                    new_v = max(0, cur - 1)
                    q_control.value = str(new_v)
                    apply_highlight(new_v)
                    self.set_cart_exact_qty(p_name, p_price, new_v, refresh_ui=False)
                    top_cart_txt.value = f"Cart: {sum(i['qty'] for i in self.cart)} pcs"
                    self.page.update()

                def on_plus(e):
                    try:
                        cur = int(q_control.value.strip() or "0")
                    except ValueError:
                        cur = 0
                    new_v = cur + 1
                    q_control.value = str(new_v)
                    apply_highlight(new_v)
                    self.set_cart_exact_qty(p_name, p_price, new_v, refresh_ui=False)
                    top_cart_txt.value = f"Cart: {sum(i['qty'] for i in self.cart)} pcs"
                    self.page.update()

                def on_type(e):
                    raw = q_control.value.strip()
                    try:
                        new_v = max(0, int(raw)) if raw else 0
                    except ValueError:
                        new_v = 0
                    apply_highlight(new_v)
                    self.set_cart_exact_qty(p_name, p_price, new_v, refresh_ui=False)
                    top_cart_txt.value = f"Cart: {sum(i['qty'] for i in self.cart)} pcs"
                    self.page.update()

                return on_minus, on_plus, on_type

            minus_fn, plus_fn, type_fn = make_handlers(name, price, qty_tf, card_box)
            qty_tf.on_change = type_fn

            card_box.content = ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text(f"Price: ৳ {price:,.2f}", size=11, color=self.theme["TEXT_MUTED"]),
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(icon=ft.Icons.REMOVE, icon_size=18, bgcolor=self.theme["BTN_NEUTRAL"], on_click=minus_fn),
                            qty_tf,
                            ft.IconButton(icon=ft.Icons.ADD, icon_size=18, bgcolor=self.theme["BTN_NEUTRAL"], on_click=plus_fn),
                        ],
                    ),
                ],
            )
            self.body_area.controls.append(card_box)

        self.page.update()



    def refresh_cart_only(self):
        self.body_area.controls.clear()
        self.floating_bottom.controls.clear()
        self.render_cart_section()
        self.page.update()

    def render_cart_section(self):
        sub_total = sum(item["total"] for item in self.cart)
        total_items = sum(item["qty"] for item in self.cart)
        disc_val = min(sub_total, max(0.0, self.order_discount))
        net_total = max(0.0, sub_total - disc_val)

        net_total_txt = ft.Text(
            f"Net: ৳ {net_total:,.0f}",
            size=15,
            weight=ft.FontWeight.BOLD,
            color=self.theme["ACCENT"],
        )
        sub_info_txt = ft.Text(
            f"Sub: ৳{sub_total:,.0f} | {total_items} pcs",
            size=10,
            color=self.theme["TEXT_MUTED"],
        )

        def on_discount_change(ev):
            raw = ev.control.value.strip()
            try:
                self.order_discount = max(0.0, float(raw)) if raw else 0.0
            except ValueError:
                self.order_discount = 0.0
            cur_sub = sum(item["total"] for item in self.cart)
            cur_disc = min(cur_sub, self.order_discount)
            cur_net = max(0.0, cur_sub - cur_disc)
            net_total_txt.value = f"Net: ৳ {cur_net:,.0f}"
            self.page.update()

        disc_tf = ft.TextField(
            label="Disc (৳)",
            value=f"{self.order_discount:g}" if self.order_discount > 0 else "",
            width=76,
            height=36,
            text_size=12,
            keyboard_type=ft.KeyboardType.NUMBER,
            content_padding=ft.padding.symmetric(horizontal=6, vertical=2),
            bgcolor=self.theme["ENTRY_BG"],
            border_color=self.theme["BORDER_COLOR"],
            on_change=on_discount_change,
        )

        self.floating_bottom.controls.clear()
        self.floating_bottom.controls.append(
            ft.Container(
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.only(top=ft.BorderSide(1, self.theme["BORDER_COLOR"])),
                padding=ft.padding.symmetric(horizontal=12, vertical=7),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        ft.Column(
                            spacing=1,
                            expand=True,
                            controls=[net_total_txt, sub_info_txt],
                        ),
                        disc_tf,
                        ft.Container(
                            bgcolor=self.theme["ACCENT"],
                            border_radius=8,
                            padding=ft.padding.symmetric(horizontal=14, vertical=10),
                            on_click=self.save_order,
                            content=ft.Row(
                                spacing=5,
                                controls=[
                                    ft.Icon(ft.Icons.CHECK_CIRCLE, color="white", size=17),
                                    ft.Text("Save", color="white", size=13, weight=ft.FontWeight.BOLD),
                                ],
                            ),
                        ),
                    ],
                ),
            )
        )

        hdr = ft.Container(
            padding=ft.padding.only(left=14, right=14, top=6, bottom=2),
            content=ft.Text(f"Order Cart Items ({total_items} pcs)", size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
        )
        self.body_area.controls.append(hdr)

        if not self.cart:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.SHOPPING_CART_OUTLINED,
                    "Your Order Cart is Empty",
                    "Search a product or tap a category above to add items.",
                )
            )
            return

        item_price_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        cart_items_col = ft.Column(spacing=6)

        for item in self.cart:
            i_name = item["name"]
            i_price = item["price"]
            i_qty = item["qty"]
            i_tot = item["total"]

            def make_cart_actions(p_n, p_p, cur_q):
                def c_minus(e):
                    self.set_cart_exact_qty(p_n, p_p, cur_q - 1, refresh_ui=True)

                def c_plus(e):
                    self.set_cart_exact_qty(p_n, p_p, cur_q + 1, refresh_ui=True)

                def c_del(e):
                    self.set_cart_exact_qty(p_n, p_p, 0, refresh_ui=True)

                return c_minus, c_plus, c_del

            cm_fn, cp_fn, cd_fn = make_cart_actions(i_name, i_price, i_qty)

            cart_items_col.controls.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=1,
                            expand=True,
                            controls=[
                                ft.Text(i_name, size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                ft.Text(f"৳{i_price:,.0f} x {i_qty} = ৳{i_tot:,.0f}", size=11, weight=ft.FontWeight.BOLD, color=item_price_fg),
                            ],
                        ),
                        ft.Row(
                            spacing=2,
                            controls=[
                                ft.IconButton(icon=ft.Icons.REMOVE, icon_size=14, width=26, height=26, bgcolor=self.theme["BTN_NEUTRAL"], on_click=cm_fn),
                                ft.Text(str(i_qty), size=12, weight=ft.FontWeight.BOLD, width=24, text_align=ft.TextAlign.CENTER, color=self.theme["TEXT_DARK"]),
                                ft.IconButton(icon=ft.Icons.ADD, icon_size=14, width=26, height=26, bgcolor=self.theme["BTN_NEUTRAL"], on_click=cp_fn),
                                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_size=15, width=26, height=26, icon_color="white", bgcolor=self.theme["DANGER"], on_click=cd_fn),
                            ],
                        ),
                    ],
                )
            )

        self.body_area.controls.append(
            ft.Container(
                margin=ft.margin.only(left=14, right=14, bottom=12),
                padding=10,
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=8,
                content=cart_items_col,
            )
        )



    def save_order(self, e=None):
        shop = self.shop_name.strip()
        phone = self.shop_phone.strip()
        addr = self.shop_address.strip()

        if not shop:
            self.show_snack("Please enter Shop Name!", is_error=True)
            return
        if not self.cart:
            self.show_snack("Please add at least one product!", is_error=True)
            return

        try:
            today = datetime.now().strftime("%Y-%m-%d")
            sub_total = sum(item["total"] for item in self.cart)
            disc_val = min(sub_total, max(0.0, self.order_discount))

            for item in self.cart:
                self.cursor.execute(
                    """
                    INSERT INTO orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (shop, phone, addr, item["name"], item["qty"], item["total"], today, disc_val),
                )

            self.cursor.execute(
                "INSERT OR IGNORE INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)",
                (shop, phone, addr, ""),
            )
            self.conn.commit()

            self.cart.clear()
            self.shop_name = ""
            self.shop_phone = ""
            self.shop_address = ""
            self.order_discount = 0.0

            self.orders_filter_date = today
            self.show_orders_list_screen()
            self.show_snack("Order saved successfully!")
        except Exception as ex:
            self.show_info_dialog("Database Error", f"Could not save order: {ex}")



    def print_all_memos_for_date(self, target_date):
        self.cursor.execute(
            "SELECT DISTINCT shop_name FROM orders WHERE order_date=? ORDER BY id ASC",
            (target_date,),
        )
        shops = [r[0] for r in self.cursor.fetchall()]
        if not shops:
            self.show_snack(f"No orders found on {target_date} to print.", is_error=True)
            return

        all_receipts = []
        for sname in shops:
            self.cursor.execute(
                "SELECT product_name, quantity, total_price, shop_phone, shop_address, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND order_date=?",
                (sname, target_date),
            )
            items = self.cursor.fetchall()
            if not items:
                continue
            s_phone = items[0][3] or "N/A"
            s_addr = items[0][4] or "N/A"
            s_sub = sum(x[2] for x in items)
            s_disc = max(x[5] for x in items)
            s_net = max(0.0, s_sub - s_disc)

            block = [
                "================================",
                f"ORDER MEMO - {target_date}",
                f"Shop: {sname}",
                f"Phone: {s_phone}",
                f"Addr: {s_addr}",
                "--------------------------------",
            ]
            for pname, qty, tprice, _, _, _ in items:
                block.append(f"{pname} x{qty} = Tk.{tprice:,.0f}")
            block.append("--------------------------------")
            if s_disc > 0:
                block.append(f"Sub Total: Tk.{s_sub:,.0f}")
                block.append(f"Discount: -Tk.{s_disc:,.0f}")
            block.append(f"NET PAYABLE: Tk.{s_net:,.0f}")
            block.append("================================")
            all_receipts.append("\n".join(block))

        final_print_text = "\n\n".join(all_receipts) + "\n\n\n"
        self.send_to_bluetooth_printer(final_print_text, title="Print All Memos")

    def show_orders_list_screen(self, selected_date=None):
        if isinstance(selected_date, str):
            self.orders_filter_date = selected_date

        self.clear_body()
        self.update_nav_bar("Orders")
        target_date = self.orders_filter_date

        self.cursor.execute(
            "SELECT shop_name, SUM(total_price), COUNT(id), MAX(COALESCE(discount, 0)) FROM orders WHERE order_date=? GROUP BY shop_name ORDER BY id DESC",
            (target_date,),
        )
        shops = self.cursor.fetchall()

        drop_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        cal_box = ft.Container(
            bgcolor=self.theme["BTN_NEUTRAL"],
            padding=ft.padding.symmetric(horizontal=8, vertical=6),
            border_radius=6,
            on_click=lambda e: self.open_date_picker(target_date, lambda d: self.show_orders_list_screen(d)),
            content=ft.Row(
                spacing=4,
                controls=[
                    ft.Icon(ft.Icons.CALENDAR_TODAY, size=14, color=drop_fg),
                    ft.Text(target_date, size=12, weight=ft.FontWeight.BOLD, color=drop_fg),
                ],
            ),
        )

        hdr_bar = ft.Container(
            bgcolor=self.theme["CARD_BG"],
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=8,
                        expand=True,
                        controls=[
                            ft.Text(
                                f"Total Orders ({len(shops)})",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["TEXT_DARK"],
                            ),
                            cal_box,
                        ],
                    ),
                    ft.IconButton(
                        icon=ft.Icons.PRINT,
                        icon_color="white",
                        bgcolor=self.theme["PRIMARY"],
                        icon_size=20,
                        tooltip="Print All Memos",
                        on_click=lambda e, d=target_date: self.print_all_memos_for_date(d),
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([hdr_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not shops:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.RECEIPT_LONG_ROUNDED,
                    f"No Orders on {target_date}",
                    "Tap the Order tab below to take a new shop order.",
                )
            )
            self.page.update()
            return

        shop_lbl_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        for shop_name, total, item_cnt, disc in shops:
            net_val = max(0.0, (total or 0.0) - (disc or 0.0))
            disc_note = f" (Disc: ৳{disc:,.0f})" if disc and disc > 0 else ""
            row = ft.Container(
                margin=ft.margin.symmetric(horizontal=16, vertical=3),
                padding=ft.padding.symmetric(horizontal=12, vertical=10),
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=8,
                on_click=lambda e, s=shop_name, d=target_date: self.show_shop_order_details(s, d),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        self._shop_avatar(shop_name, size=34),
                        ft.Column(
                            spacing=1,
                            expand=True,
                            controls=[
                                ft.Text(shop_name, size=14, weight=ft.FontWeight.BOLD, color=shop_lbl_fg),
                                ft.Text(f"{item_cnt} items ordered{disc_note}", size=11, color=self.theme["TEXT_MUTED"]),
                            ],
                        ),
                        ft.Text(f"৳ {net_val:,.0f}", size=14, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                    ],
                ),
            )
            self.body_area.controls.append(row)

        self.page.update()



    def show_shop_order_details(self, shop_name, order_date=None):
        self.clear_body()
        target_date = order_date or self.orders_filter_date

        self.cursor.execute(
            "SELECT id, product_name, quantity, total_price, shop_phone, shop_address, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND order_date=?",
            (shop_name, target_date),
        )
        items = self.cursor.fetchall()

        if not items:
            self.show_orders_list_screen(target_date)
            return

        shop_phone = items[0][4] or "N/A"
        shop_addr = items[0][5] or "N/A"
        sub_bill = sum(row[3] for row in items)
        disc_bill = max(row[6] for row in items)
        net_bill = max(0.0, sub_bill - disc_bill)

        memo_total_txt = ft.Text(f"Net: ৳ {net_bill:,.0f}", size=15, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])
        disc_sub_txt = ft.Text(
            f"Sub: ৳{sub_bill:,.0f} | Disc: ৳{disc_bill:,.0f}" if disc_bill > 0 else f"Phone: {shop_phone}",
            size=11,
            color=self.theme["TEXT_DARK"],
        )

        def print_single_memo(e=None):
            self.cursor.execute(
                "SELECT product_name, quantity, total_price, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND order_date=?",
                (shop_name, target_date),
            )
            cur_items = self.cursor.fetchall()
            cur_sub = sum(r[2] for r in cur_items)
            cur_disc = max(r[3] for r in cur_items) if cur_items else 0.0
            cur_net = max(0.0, cur_sub - cur_disc)
            lines = [
                "================================",
                f"ORDER MEMO - {target_date}",
                f"Shop: {shop_name}",
                f"Phone: {shop_phone}",
                f"Addr: {shop_addr}",
                "--------------------------------",
            ]
            for pname, qty, tprice, _ in cur_items:
                lines.append(f"{pname} x{qty} = Tk.{tprice:,.0f}")
            lines.append("--------------------------------")
            if cur_disc > 0:
                lines.append(f"Sub Total: Tk.{cur_sub:,.0f}")
                lines.append(f"Discount: -Tk.{cur_disc:,.0f}")
            lines.append(f"NET PAYABLE: Tk.{cur_net:,.0f}")
            lines.append("================================\n\n\n")

            self.send_to_bluetooth_printer("\n".join(lines), title="Memo Receipt")

        def export_single_memo_pdf(e=None):
            try:
                self.cursor.execute(
                    "SELECT product_name, quantity, total_price, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND order_date=?",
                    (shop_name, target_date),
                )
                cur_items = self.cursor.fetchall()
                cur_sub = sum(r[2] for r in cur_items)
                cur_disc = max(r[3] for r in cur_items) if cur_items else 0.0
                cur_net = max(0.0, cur_sub - cur_disc)

                meta = [
                    f"Invoice Date: {target_date}",
                    f"Shop Name: {shop_name}",
                    f"Phone: {shop_phone}  |  Address: {shop_addr}",
                ]
                t_rows = []
                for pname, qty, tprice, _ in cur_items:
                    u_p = (tprice / qty) if qty > 0 else 0
                    t_rows.append((pname, f"Tk.{u_p:,.0f}", str(qty), f"Tk.{tprice:,.0f}"))

                f_lines = []
                if cur_disc > 0:
                    f_lines.append(f"Sub Total: Tk.{cur_sub:,.0f}")
                    f_lines.append(f"Discount: -Tk.{cur_disc:,.0f}")
                f_lines.append(f"NET PAYABLE: Tk.{cur_net:,.0f}")

                _, saved_fname = self.create_invoice_pdf(
                    f"Memo_{shop_name}_{target_date}.pdf",
                    "CUSTOMER ORDER INVOICE",
                    meta,
                    t_rows,
                    f_lines,
                )
                self.show_info_dialog(
                    "PDF Invoice Saved",
                    f"File: {saved_fname}\n"
                    "Location: Download/Easy_Order_PDF/",
                )
            except Exception as ex:
                self.show_info_dialog("PDF Error", f"Could not create PDF: {ex}")



        top_bar = ft.Container(
            padding=ft.padding.symmetric(horizontal=16, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(lambda e: self.show_orders_list_screen(target_date)),
                    ft.Text(f"Date: {target_date}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_MUTED"]),
                ],
            ),
        )

        shop_hdr_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        info_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=16, vertical=4),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.5, self.theme["SECONDARY"]),
            border_radius=10,
            padding=ft.padding.symmetric(horizontal=12, vertical=10),
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self._shop_avatar(shop_name, size=34),
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    ft.Text(shop_name, size=14, weight=ft.FontWeight.BOLD, color=shop_hdr_fg),
                                    ft.Text(f"Addr: {shop_addr}", size=11, color=self.theme["TEXT_MUTED"]),
                                ],
                            ),
                            ft.Row(
                                spacing=3,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.CALL,
                                        icon_color="white",
                                        bgcolor=self.theme["ACCENT"],
                                        icon_size=16,
                                        width=32,
                                        height=32,
                                        tooltip="Call Shop",
                                        on_click=lambda e: self._call_shop(shop_phone),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.PICTURE_AS_PDF,
                                        icon_color="white",
                                        bgcolor=self.theme["DANGER"],
                                        icon_size=16,
                                        width=32,
                                        height=32,
                                        tooltip="Save PDF Invoice",
                                        on_click=export_single_memo_pdf,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.PRINT,
                                        icon_color="white",
                                        bgcolor=self.theme["PRIMARY"],
                                        icon_size=16,
                                        width=32,
                                        height=32,
                                        tooltip="Print / Share Memo",
                                        on_click=print_single_memo,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Text("- - - - - - - - - - - - - - - - - - - - - - - - -", size=10, color=self.theme["TEXT_MUTED"]),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            disc_sub_txt,
                            memo_total_txt,
                        ],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_bar, info_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        for oid, pname, qty, tprice, _, _, _ in items:
            unit_price = (tprice / qty) if qty > 0 else 0
            qty_txt = ft.Text(str(qty), size=14, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], width=28, text_align=ft.TextAlign.CENTER)
            price_txt = ft.Text(f"৳{unit_price:,.0f} x {qty} = ৳{tprice:,.0f}", size=11, color=self.theme["TEXT_MUTED"])

            row = ft.Container(
                margin=ft.margin.symmetric(horizontal=16, vertical=3),
                padding=ft.padding.symmetric(horizontal=12, vertical=10),
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=6,
            )

            def make_adj(item_id, u_price, q_ctrl, p_ctrl, r_ctrl):
                def on_m(e):
                    self.adjust_saved_item_qty(item_id, -1, u_price, q_ctrl, p_ctrl, r_ctrl, shop_name, target_date, memo_total_txt, disc_sub_txt)

                def on_p(e):
                    self.adjust_saved_item_qty(item_id, 1, u_price, q_ctrl, p_ctrl, r_ctrl, shop_name, target_date, memo_total_txt, disc_sub_txt)

                return on_m, on_p

            m_fn, p_fn = make_adj(oid, unit_price, qty_txt, price_txt, row)

            row.content = ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Text(pname, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            price_txt,
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(icon=ft.Icons.REMOVE, icon_size=18, bgcolor=self.theme["BTN_NEUTRAL"], on_click=m_fn),
                            qty_txt,
                            ft.IconButton(icon=ft.Icons.ADD, icon_size=18, bgcolor=self.theme["BTN_NEUTRAL"], on_click=p_fn),
                        ],
                    ),
                ],
            )
            self.body_area.controls.append(row)

        self.page.update()

    def adjust_saved_item_qty(self, oid, delta, unit_price, qty_txt, price_txt, row_ctrl, shop_name, target_date, memo_total_txt, disc_sub_txt):
        self.cursor.execute("SELECT quantity FROM orders WHERE id=?", (oid,))
        res = self.cursor.fetchone()
        if not res:
            return
        new_qty = res[0] + delta

        def refresh_grand():
            self.cursor.execute(
                "SELECT SUM(total_price), MAX(COALESCE(discount, 0)) FROM orders WHERE shop_name=? AND order_date=?",
                (shop_name, target_date),
            )
            g_row = self.cursor.fetchone()
            if not g_row or g_row[0] is None:
                self.show_orders_list_screen(target_date)
            else:
                new_sub = g_row[0]
                cur_disc = min(new_sub, g_row[1] or 0.0)
                new_net = max(0.0, new_sub - cur_disc)
                memo_total_txt.value = f"Net: ৳ {new_net:,.0f}"
                if cur_disc > 0:
                    disc_sub_txt.value = f"Sub: ৳{new_sub:,.0f} | Disc: ৳{cur_disc:,.0f}"
                self.page.update()

        if new_qty <= 0:
            def do_remove():
                self.cursor.execute("DELETE FROM orders WHERE id=?", (oid,))
                self.conn.commit()
                if row_ctrl in self.body_area.controls:
                    self.body_area.controls.remove(row_ctrl)
                refresh_grand()

            self.show_confirm_dialog("Remove Item", "Remove this item from order?", do_remove)
            return

        new_total = new_qty * unit_price
        self.cursor.execute(
            "UPDATE orders SET quantity=?, total_price=? WHERE id=?",
            (new_qty, new_total, oid),
        )
        self.conn.commit()
        qty_txt.value = str(new_qty)
        price_txt.value = f"৳{unit_price:,.0f} x {new_qty} = ৳{new_total:,.0f}"
        refresh_grand()



    def show_summary_screen(self, selected_date=None):
        if isinstance(selected_date, str):
            self.summary_filter_date = selected_date

        self.clear_body()
        self.update_nav_bar("Godown")
        target_date = self.summary_filter_date

        self.cursor.execute(
            "SELECT product_name, SUM(quantity), SUM(total_price) FROM orders WHERE TRIM(order_date)=? GROUP BY product_name ORDER BY product_name",
            (target_date.strip(),),
        )
        rows = self.cursor.fetchall()

        self.cursor.execute(
            "SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM orders WHERE TRIM(order_date)=? GROUP BY shop_name)",
            (target_date.strip(),),
        )
        total_disc = self.cursor.fetchone()[0] or 0.0

        def build_summary_print_text():
            if not rows:
                return ""
            tot_p = sum((r[1] or 0) for r in rows)
            g_sub = sum((r[2] or 0.0) for r in rows)
            g_net = max(0.0, g_sub - total_disc)
            lines = [
                "================================",
                f"GODOWN SUMMARY - {target_date}",
                "--------------------------------",
            ]
            for pname, qty, tprice in rows:
                lines.append(f"{pname}: {qty or 0} pcs = Tk.{tprice or 0:,.0f}")
            lines.append("--------------------------------")
            lines.append(f"Total Items: {tot_p} pcs ({len(rows)} types)")
            if total_disc > 0:
                lines.append(f"Total Discount: -Tk.{total_disc:,.0f}")
            lines.append(f"NET GRAND TOTAL: Tk.{g_net:,.0f}")
            lines.append("================================\n\n\n")
            return "\n".join(lines)

        def print_summary(e=None):
            if not rows:
                self.show_snack("No summary data to print!", is_error=True)
                return
            self.send_to_bluetooth_printer(build_summary_print_text(), title="Print Summary")

        def export_summary_pdf(e=None):
            if not rows:
                self.show_snack("No summary data for PDF!", is_error=True)
                return
            try:
                tot_p = sum((r[1] or 0) for r in rows)
                g_sub = sum((r[2] or 0.0) for r in rows)
                g_net = max(0.0, g_sub - total_disc)

                meta = [
                    f"Report Date: {target_date}",
                    f"Total Unique Products: {len(rows)}  |  Total Quantity: {tot_p} pcs",
                ]
                t_rows = []
                for pname, qty, tprice in rows:
                    q_v = qty or 0
                    p_v = tprice or 0.0
                    u_p = (p_v / q_v) if q_v > 0 else 0
                    t_rows.append((pname, f"Tk.{u_p:,.0f}", str(q_v), f"Tk.{p_v:,.0f}"))

                f_lines = [f"Total Quantity: {tot_p} pcs"]
                if total_disc > 0:
                    f_lines.append(f"Sub Total: Tk.{g_sub:,.0f}")
                    f_lines.append(f"Total Discount: -Tk.{total_disc:,.0f}")
                f_lines.append(f"NET GRAND TOTAL: Tk.{g_net:,.0f}")

                _, saved_fname = self.create_invoice_pdf(
                    f"Godown_Summary_{target_date}.pdf",
                    "GODOWN STOCK & ORDER SUMMARY",
                    meta,
                    t_rows,
                    f_lines,
                )
                self.show_info_dialog(
                    "Godown PDF Saved",
                    f"File: {saved_fname}\n"
                    "Location: Download/Easy_Order_PDF/",
                )
            except Exception as ex:
                self.show_info_dialog("PDF Error", f"Could not create PDF: {ex}")

        drop_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        cal_box = ft.Container(
            bgcolor=self.theme["BTN_NEUTRAL"],
            padding=ft.padding.symmetric(horizontal=8, vertical=6),
            border_radius=6,
            on_click=lambda e: self.open_date_picker(target_date, lambda d: self.show_summary_screen(d)),
            content=ft.Row(
                spacing=4,
                controls=[
                    ft.Icon(ft.Icons.CALENDAR_TODAY, size=14, color=drop_fg),
                    ft.Text(target_date, size=12, weight=ft.FontWeight.BOLD, color=drop_fg),
                ],
            ),
        )

        hdr_bar = ft.Container(
            bgcolor=self.theme["CARD_BG"],
            padding=ft.padding.symmetric(horizontal=14, vertical=10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=6,
                        expand=True,
                        controls=[
                            ft.Text(
                                "Godown Summary",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=self.theme["TEXT_DARK"],
                            ),
                            cal_box,
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.PICTURE_AS_PDF,
                                icon_color="white",
                                bgcolor=self.theme["DANGER"],
                                icon_size=18,
                                width=34,
                                height=34,
                                tooltip="Save Summary PDF",
                                on_click=export_summary_pdf,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.PRINT,
                                icon_color="white",
                                bgcolor=self.theme["PRIMARY"],
                                icon_size=18,
                                width=34,
                                height=34,
                                tooltip="Print Summary",
                                on_click=print_summary,
                            ),
                        ],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([hdr_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not rows:
            self.body_area.controls.append(
                self._empty_state_card(
                    ft.Icons.INVENTORY_ROUNDED,
                    f"No Godown Data for {target_date}",
                    "Product summary will appear automatically once orders are placed.",
                )
            )
            self.page.update()
            return

        total_pcs = sum((r[1] or 0) for r in rows)
        sub_total = sum((r[2] or 0.0) for r in rows)
        grand_total = max(0.0, sub_total - total_disc)

        strip_fg = "white" if self.is_dark_mode else self.theme["PRIMARY"]
        tot_bar = ft.Container(
            bgcolor=self.theme["STRIP_BG"],
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        f"Total Ordered: {total_pcs} pcs ({len(rows)} items)",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=strip_fg,
                        expand=True,
                    ),
                    ft.Text(
                        f"৳ {grand_total:,.0f}",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=self.theme["ACCENT"],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([tot_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        for pname, qty, tprice in rows:
            q_val = qty or 0
            p_val = tprice or 0.0
            card = ft.Container(
                margin=ft.margin.symmetric(horizontal=16, vertical=3),
                padding=ft.padding.symmetric(horizontal=14, vertical=12),
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=6,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(pname, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                        ft.Text(f"{q_val} pcs | ৳{p_val:,.0f}", size=13, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                    ],
                ),
            )
            self.body_area.controls.append(card)

        self.page.update()



def main(page: ft.Page):
    try:
        SalesmanOrderAppPro(page)
    except Exception:
        page.bgcolor = "#FFFFFF"
        page.add(
            ft.Column(
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Text("App Error:", color="red", size=18, weight=ft.FontWeight.BOLD),
                    ft.Text(traceback.format_exc(), color="black", size=12, selectable=True),
                ],
            )
        )
        page.update()

if __name__ == "__main__":
    if hasattr(ft, "app"):
        ft.app(target=main)
    elif hasattr(ft, "run"):
        ft.run(main)
