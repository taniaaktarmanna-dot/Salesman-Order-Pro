import flet as ft
from datetime import datetime, timedelta


class HomeReportMixin:
    def show_home_screen(self, e=None):
        self.clear_body(scrollable=False)
        self.update_nav_bar("Home")
        now_dt = datetime.now()
        today = now_dt.strftime("%Y-%m-%d")
        cur_month = now_dt.strftime("%Y-%m")

        hdr = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=6, bottom=0),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text("DASHBOARD", size=19, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text(f"Date: {today}", size=11, color=self.theme["TEXT_MUTED"]),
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
            """
            SELECT
                (SELECT SUM(total_price) FROM orders WHERE order_date=?),
                (SELECT SUM(quantity) FROM orders WHERE order_date=?),
                (SELECT COUNT(DISTINCT product_name) FROM orders WHERE order_date=?),
                (SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM orders WHERE order_date=? GROUP BY shop_name)),
                (SELECT SUM(total_price) FROM delivered_orders WHERE order_date LIKE ?),
                (SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM delivered_orders WHERE order_date LIKE ? GROUP BY order_date, shop_name))
            """,
            (today, today, today, today, f"{cur_month}%", f"{cur_month}%"),
        )
        res = self.cursor.fetchone()
        raw_today_ord = res[0] or 0.0
        today_qty = res[1] or 0
        today_unique_prods = res[2] or 0
        today_disc = res[3] or 0.0
        raw_month_sales = res[4] or 0.0
        month_disc = res[5] or 0.0

        today_ordered = max(0.0, raw_today_ord - today_disc)
        total_month_sales = max(0.0, raw_month_sales - month_disc)
        total_month_target = self.get_monthly_total_target()
        icon_bg = "#0F172A" if self.is_dark_mode else self.theme["STRIP_BG"]

        def stat_card(title, val, accent_color, icon_name):
            return ft.Container(
                expand=True,
                padding=ft.padding.symmetric(horizontal=9, vertical=7),
                bgcolor=self.theme["CARD_BG"],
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
                                ft.Text(title, size=10.5, color=self.theme["TEXT_MUTED"]),
                                ft.Text(val, size=13.5, weight=ft.FontWeight.BOLD, color=accent_color),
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
            )

        stats_grid = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=1),
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            stat_card("Today's Ordered", f"৳ {today_ordered:,.0f}", self.theme["SECONDARY"], ft.Icons.PAYMENTS_ROUNDED),
                            stat_card("Total Sales", f"৳ {total_month_sales:,.0f}", self.theme["ACCENT"], ft.Icons.TRENDING_UP_ROUNDED),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            stat_card("Today's SKU", f"{today_qty} pcs ({today_unique_prods})", self.theme["WARNING"], ft.Icons.SHOPPING_BAG_ROUNDED),
                            stat_card("Total Target's", f"৳ {total_month_target:,.0f}", self.theme["PRIMARY"], ft.Icons.TRACK_CHANGES_ROUNDED),
                        ],
                    ),
                ],
            ),
        )
        rem_target = max(0.0, total_month_target - total_month_sales)
        rem_days = self.get_remaining_working_days()
        todays_target = (rem_target / rem_days) if rem_target > 0 else 0.0
        if todays_target > 0:
            today_pct = min(1.0, today_ordered / todays_target)
        else:
            today_pct = 1.0 if (total_month_target > 0 and rem_target <= 0) else 0.0
        today_pct_int = int(today_pct * 100)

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
                            ft.Text(f"Today's Targets: ৳ {today_ordered:,.0f} / ৳ {todays_target:,.0f}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text(f"{today_pct_int}%", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                        ],
                    ),
                    ft.ProgressBar(value=today_pct, height=7, color=self.theme["ACCENT"], bgcolor=self.theme["BTN_NEUTRAL"], border_radius=4),
                ],
            ),
        )

        month_pct = min(1.0, total_month_sales / total_month_target) if total_month_target > 0 else 0.0
        month_pct_int = int(month_pct * 100)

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
                            ft.Text(f"This Month Target's: ৳ {total_month_sales:,.0f} / ৳ {total_month_target:,.0f}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                            ft.Text(f"{month_pct_int}%", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                        ],
                    ),
                    ft.ProgressBar(value=month_pct, height=7, color=self.theme["SECONDARY"], bgcolor=self.theme["BTN_NEUTRAL"], border_radius=4),
                ],
            ),
        )

        self.cursor.execute("SELECT product_name, SUM(quantity) as q FROM orders WHERE order_date=? GROUP BY product_name ORDER BY q DESC LIMIT 1", (today,))
        top_prod = self.cursor.fetchone()
        top_text = f"Top Item Today: {top_prod[0]} ({top_prod[1]} pcs)" if top_prod else "Top Item Today: None"

        self.cursor.execute("SELECT shop_name FROM orders WHERE order_date=? ORDER BY id DESC LIMIT 1", (today,))
        last_shop_row = self.cursor.fetchone()
        if last_shop_row:
            last_shop_name = last_shop_row[0]
            self.cursor.execute("SELECT SUM(total_price), MAX(COALESCE(discount, 0)) FROM orders WHERE order_date=? AND shop_name=?", (today, last_shop_name))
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
            return ft.Container(
                expand=True,
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1.2, self.theme["BORDER_COLOR"]),
                border_radius=8,
                padding=ft.padding.symmetric(vertical=10, horizontal=6),
                alignment=ft.alignment.center,
                on_click=on_click,
                content=ft.Row(spacing=6, alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Icon(icon_name, size=16, color=icon_color), ft.Text(text, color=self.theme["TEXT_DARK"], weight=ft.FontWeight.BOLD, size=11.5)]),
            )

        primary_order_btn = ft.Container(
            bgcolor=self.theme["ACCENT"],
            border_radius=8,
            padding=ft.padding.symmetric(vertical=10),
            alignment=ft.alignment.center,
            on_click=lambda e: self.show_order_screen(),
            content=ft.Row(spacing=6, alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.ADD_SHOPPING_CART_ROUNDED, color="white", size=18), ft.Text("Take New Order", color="white", weight=ft.FontWeight.BOLD, size=13)]),
        )

        actions_col = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=2),
            content=ft.Column(
                spacing=6,
                controls=[
                    primary_order_btn,
                    ft.Row(spacing=8, controls=[card_action_btn("Manage Shops", ft.Icons.STORE_ROUNDED, self.theme["SECONDARY"], lambda e: self.show_manage_shops_screen()), card_action_btn("Manage Products", ft.Icons.CATEGORY_ROUNDED, self.theme["PRIMARY"], lambda e: self.show_manage_products_screen())]),
                    ft.Row(spacing=8, controls=[card_action_btn("Monthly Report", ft.Icons.BAR_CHART_ROUNDED, "#7C3AED", lambda e: self.show_monthly_report_screen()), card_action_btn("Due Khata", ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, self.theme["DANGER"], lambda e: self.show_due_khata_screen())]),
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
            on_select(datetime.now().strftime("%Y-%m"))

        def pick_last_month(ev):
            first_day = datetime.now().replace(day=1)
            dlg.open = False
            on_select((first_day - timedelta(days=1)).strftime("%Y-%m"))

        def apply_month(ev):
            try:
                chosen = datetime(int(yr_tf.value.strip()), int(mo_tf.value.strip()), 1).strftime("%Y-%m")
                dlg.open = False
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
                    ft.Row(spacing=6, controls=[
                        ft.Container(expand=True, bgcolor=self.theme["ACCENT"], border_radius=6, padding=ft.padding.symmetric(vertical=9), alignment=ft.alignment.center, on_click=pick_this_month, content=ft.Text("This Month", color="white", size=12, weight=ft.FontWeight.BOLD)),
                        ft.Container(expand=True, bgcolor=self.theme["SECONDARY"], border_radius=6, padding=ft.padding.symmetric(vertical=9), alignment=ft.alignment.center, on_click=pick_last_month, content=ft.Text("Last Month", color="white", size=12, weight=ft.FontWeight.BOLD)),
                    ]),
                    ft.Row(spacing=8, controls=[yr_tf, mo_tf]),
                ],
            ),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Apply", bgcolor=self.theme["PRIMARY"], color="white", on_click=apply_month)],
        )
        self._open_overlay(dlg)

    def show_monthly_report_screen(self, selected_month=None, selected_tab=None):
        if isinstance(selected_month, str):
            self.report_filter_month = selected_month
        if isinstance(selected_tab, str):
            self.report_tab = selected_tab

        self.clear_body()
        m_prefix = self.report_filter_month

        self.cursor.execute("SELECT SUM(total_price), SUM(quantity), COUNT(DISTINCT shop_name), COUNT(DISTINCT order_date) FROM delivered_orders WHERE order_date LIKE ?", (f"{m_prefix}%",))
        m_res = self.cursor.fetchone()
        m_raw, m_qty, m_shops, m_days = m_res[0] or 0.0, m_res[1] or 0, m_res[2] or 0, m_res[3] or 0

        self.cursor.execute("SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM delivered_orders WHERE order_date LIKE ? GROUP BY order_date, shop_name)", (f"{m_prefix}%",))
        m_disc = self.cursor.fetchone()[0] or 0.0
        m_net = max(0.0, m_raw - m_disc)

        cost_map = {r[1]: (r[4] or 0.0) for r in self.cached_products}
        self.cursor.execute("SELECT product_name, SUM(quantity) as q, SUM(total_price) FROM delivered_orders WHERE order_date LIKE ? GROUP BY product_name ORDER BY q DESC", (f"{m_prefix}%",))
        top_prods = self.cursor.fetchall()
        total_cost = sum((pq or 0) * cost_map.get(pn, 0.0) for pn, pq, _ in top_prods)
        m_profit = m_net - total_cost

        self.cursor.execute("SELECT shop_name, SUM(sub_t - disc_t) as net_s FROM (SELECT shop_name, order_date, SUM(total_price) as sub_t, MAX(COALESCE(discount, 0)) as disc_t FROM delivered_orders WHERE order_date LIKE ? GROUP BY shop_name, order_date) GROUP BY shop_name ORDER BY net_s DESC", (f"{m_prefix}%",))
        top_shops = self.cursor.fetchall()

        def print_monthly(ev=None):
            lines = ["================================", "EasyOrder", f"MONTHLY SALES REPORT - {m_prefix}", "--------------------------------", f"Active Days: {m_days} days", f"Shops Covered: {m_shops} shops", f"Total Quantity: {m_qty} pcs", f"Net Monthly Sales: Tk.{m_net:,.0f}", "--------------------------------", "SELLING PRODUCTS:"]
            for pn, pq, pt in top_prods:
                lines.append(f"- {pn}: {pq} pcs (Tk.{pt:,.0f})")
            lines.append("================================\n\n\n")
            self.send_to_bluetooth_printer("\n".join(lines), title="Monthly Report")

        drop_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        month_btn = ft.Container(
            bgcolor=self.theme["BTN_NEUTRAL"],
            padding=ft.padding.symmetric(horizontal=9, vertical=6),
            border_radius=6,
            on_click=lambda e: self._open_month_picker(m_prefix, lambda m: self.show_monthly_report_screen(selected_month=m)),
            content=ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.CALENDAR_MONTH, size=14, color=drop_fg), ft.Text(m_prefix, size=12, weight=ft.FontWeight.BOLD, color=drop_fg)]),
        )

        top_nav = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=7),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Monthly Report", size=15, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Row(spacing=4, controls=[month_btn, ft.IconButton(icon=ft.Icons.PRINT, icon_color="white", bgcolor=self.theme["PRIMARY"], icon_size=18, width=34, height=34, on_click=print_monthly)]),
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
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Net Monthly Sales:", size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_MUTED"]), ft.Text(f"৳ {m_net:,.0f}", size=18, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])]),
                    ft.Divider(height=1, color=self.theme["BORDER_COLOR"]),
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"Days: {m_days}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"Shops: {m_shops}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]), ft.Text(f"Qty: {m_qty}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["WARNING"]), ft.Text(f"Profit: ৳{m_profit:,.0f}", size=11.5, weight=ft.FontWeight.BOLD, color="#10B981")]),
                ],
            ),
        )

        is_prod_tab = self.report_tab == "products"
        tab_bar = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=3,
            bgcolor=self.theme["BTN_NEUTRAL"],
            border_radius=8,
            content=ft.Row(
                spacing=4,
                controls=[
                    ft.Container(expand=True, padding=ft.padding.symmetric(vertical=7, horizontal=4), border_radius=6, alignment=ft.alignment.center, bgcolor=self.theme["PRIMARY"] if is_prod_tab else "transparent", on_click=lambda e: self.show_monthly_report_screen(selected_tab="products"), content=ft.Text("Total Selling products", size=11, weight=ft.FontWeight.BOLD, color="white" if is_prod_tab else self.theme["TEXT_DARK"], text_align=ft.TextAlign.CENTER, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)),
                    ft.Container(expand=True, padding=ft.padding.symmetric(vertical=7, horizontal=4), border_radius=6, alignment=ft.alignment.center, bgcolor=self.theme["PRIMARY"] if not is_prod_tab else "transparent", on_click=lambda e: self.show_monthly_report_screen(selected_tab="shops"), content=ft.Text("Total Orders Shop", size=11, weight=ft.FontWeight.BOLD, color="white" if not is_prod_tab else self.theme["TEXT_DARK"], text_align=ft.TextAlign.CENTER, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_nav, summary_card, tab_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        if not top_prods and not top_shops:
            self.body_area.controls.append(self._empty_state_card(ft.Icons.BAR_CHART_ROUNDED, f"No Delivered Sales in {m_prefix}", "Confirm deliveries from Orders page to see monthly sales report."))
            self.page.update()
            return

        if is_prod_tab:
            for idx, (pn, pq, pt) in enumerate(top_prods, start=1):
                self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=2), padding=ft.padding.symmetric(horizontal=12, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=6, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"{idx}. {pn}", size=12.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True), ft.Text(f"{pq} pcs | ৳{pt:,.0f}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])])))
        else:
            for idx, (sn, st) in enumerate(top_shops, start=1):
                self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=2), padding=ft.padding.symmetric(horizontal=12, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=6, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"{idx}. {sn}", size=12.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True), ft.Text(f"৳ {st:,.0f}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"])])))

        self.page.update()
    def open_due_entry_dialog(self, default_type="DUE", preset_shop="", preset_phone="", preset_amount="", preset_note=""):
        self.cursor.execute("SELECT DISTINCT shop_name, COALESCE(shop_phone, '') FROM due_ledger ORDER BY shop_name")
        due_phone_map = {r[0]: r[1] for r in self.cursor.fetchall()}
        for _, sname, sphone, _, _ in self.cached_shops:
            if sname not in due_phone_map:
                due_phone_map[sname] = sphone or ""

        entry_type = [default_type]
        suggest_col = ft.Column(spacing=3)

        def on_due_shop_change(ev):
            typed = (ev.control.value or "").strip().lower()
            suggest_col.controls.clear()
            if typed:
                for m_name, m_phone in [(k, v) for k, v in due_phone_map.items() if typed in k.lower()][:4]:
                    suggest_col.controls.append(ft.Container(padding=6, bgcolor=self.theme["STRIP_BG"], border_radius=4, on_click=lambda e, n=m_name: fill_due_shop(n), content=ft.Text(f"→ {m_name}" + (f" ({m_phone})" if m_phone else ""), size=11, weight=ft.FontWeight.BOLD, color="white" if self.is_dark_mode else self.theme["PRIMARY"])))
            self.page.update()

        def fill_due_shop(name_val):
            shop_tf.value = name_val
            suggest_col.controls.clear()
            self.page.update()

        shop_tf = ft.TextField(label="SHOP NAME", value=preset_shop, text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4), on_change=on_due_shop_change)
        amt_tf = ft.TextField(label="Amount (৳) *", value=str(preset_amount) if preset_amount else "", keyboard_type=ft.KeyboardType.NUMBER, text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        note_tf = ft.TextField(label="Note (যেমন: চাল ও তেলের বাকি)", value=preset_note, text_size=12, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        btn_due = ft.Container(expand=True, padding=ft.padding.symmetric(vertical=8), border_radius=6, alignment=ft.alignment.center, bgcolor=self.theme["DANGER"] if entry_type[0] == "DUE" else self.theme["BTN_NEUTRAL"], content=ft.Text("+ বাকি (Due)", size=12, weight=ft.FontWeight.BOLD, color="white" if entry_type[0] == "DUE" else self.theme["TEXT_DARK"]))
        btn_pay = ft.Container(expand=True, padding=ft.padding.symmetric(vertical=8), border_radius=6, alignment=ft.alignment.center, bgcolor=self.theme["ACCENT"] if entry_type[0] == "PAY" else self.theme["BTN_NEUTRAL"], content=ft.Text("- জমা (Receive)", size=12, weight=ft.FontWeight.BOLD, color="white" if entry_type[0] == "PAY" else self.theme["TEXT_DARK"]))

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
            s_val, raw_amt, n_val = shop_tf.value.strip(), amt_tf.value.strip(), note_tf.value.strip()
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
            ph = preset_phone or due_phone_map.get(s_val, "")
            stamp = datetime.now().strftime("%Y-%m-%d %I:%M %p")
            self.cursor.execute("INSERT INTO due_ledger (shop_name, shop_phone, entry_type, amount, note, entry_date) VALUES (?, ?, ?, ?, ?, ?)", (s_val, ph, entry_type[0], val, n_val, stamp))
            self.conn.commit()
            dlg.open = False
            self.show_due_khata_screen()
            self.show_snack("বাকি খাতায় হিসাব সেভ হয়েছে!")

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("বাকি / জমা এন্ট্রি", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=290, spacing=8, controls=[ft.Row(spacing=6, controls=[btn_due, btn_pay]), shop_tf, suggest_col, amt_tf, note_tf]),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Save", bgcolor=self.theme["PRIMARY"], color="white", on_click=save_entry)],
        )
        self._open_overlay(dlg)

    def show_shop_due_history(self, shop_name, shop_phone=""):
        self.clear_body()
        self.cursor.execute("SELECT id, entry_type, amount, note, entry_date FROM due_ledger WHERE shop_name=? ORDER BY id DESC", (shop_name,))
        entries = self.cursor.fetchall()
        tot_due = sum(r[2] for r in entries if r[1] == "DUE")
        tot_pay = sum(r[2] for r in entries if r[1] == "PAY")
        net_due = max(0.0, tot_due - tot_pay)

        def print_due_statement(ev=None):
            lines = ["================================", "EasyOrder", "DUE KHATA STATEMENT", f"Shop: {shop_name}", f"Phone: {shop_phone or 'N/A'}", "--------------------------------"]
            for _, etype, amt, note, edate in entries:
                lines.append(f"{edate[:10]} | {'+DUE' if etype == 'DUE' else '-PAID'}: Tk.{amt:,.0f}{f' ({note})' if note else ''}")
            lines.extend(["--------------------------------", f"Total Due: Tk.{tot_due:,.0f}", f"Total Paid: Tk.{tot_pay:,.0f}", f"NET DUE BALANCE: Tk.{net_due:,.0f}", "================================\n\n\n"])
            self.send_to_bluetooth_printer("\n".join(lines), title="Due Statement")

        top_bar = ft.Container(padding=ft.padding.symmetric(horizontal=15, vertical=6), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[self._back_btn(self.show_due_khata_screen), ft.Text(shop_name, size=15, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True), ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.CALL, icon_color="white", bgcolor=self.theme["ACCENT"], icon_size=17, width=34, height=34, on_click=lambda e: self._call_shop(shop_phone)), ft.IconButton(icon=ft.Icons.PRINT, icon_color="white", bgcolor=self.theme["PRIMARY"], icon_size=17, width=34, height=34, on_click=print_due_statement)])]))
        bal_card = ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=4), padding=10, bgcolor=self.theme["CARD_BG"], border=ft.border.all(1.5, self.theme["DANGER"]), border_radius=8, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=2, expand=True, controls=[ft.Text(f"মোট বাকি: ৳{tot_due:,.0f} | জমা: ৳{tot_pay:,.0f}", size=11, color=self.theme["TEXT_MUTED"]), ft.Text(f"বর্তমান নিট বাকি: ৳ {net_due:,.0f}", size=14, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"])]), ft.Row(spacing=4, controls=[ft.Container(bgcolor=self.theme["DANGER"], border_radius=6, padding=ft.padding.symmetric(horizontal=9, vertical=7), on_click=lambda e: self.open_due_entry_dialog("DUE", shop_name, shop_phone), content=ft.Text("+ বাকি", color="white", size=11.5, weight=ft.FontWeight.BOLD)), ft.Container(bgcolor=self.theme["ACCENT"], border_radius=6, padding=ft.padding.symmetric(horizontal=9, vertical=7), on_click=lambda e: self.open_due_entry_dialog("PAY", shop_name, shop_phone), content=ft.Text("- জমা", color="white", size=11.5, weight=ft.FontWeight.BOLD))])]))

        self.frozen_top.controls.extend([top_bar, bal_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        for did, etype, amt, note, edate in entries:
            is_due = etype == "DUE"
            self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=ft.padding.symmetric(horizontal=12, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=6, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=2, expand=True, controls=[ft.Text(f"{'বাকি (Due)' if is_due else 'জমা (Received)'}: ৳ {amt:,.0f}", size=13, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"] if is_due else self.theme["ACCENT"]), ft.Text(f"{edate} {('• ' + note) if note else ''}", size=11, color=self.theme["TEXT_MUTED"])]), ft.IconButton(icon=ft.Icons.DELETE, icon_color="white", bgcolor=self.theme["DANGER"], icon_size=15, width=30, height=30, on_click=lambda e, i=did, s=shop_name, p=shop_phone: self.delete_due_entry(i, s, p))])))
        self.page.update()

    def delete_due_entry(self, did, shop_name, shop_phone):
        def do_del():
            self.cursor.execute("DELETE FROM due_ledger WHERE id=?", (did,))
            self.conn.commit()
            self.show_shop_due_history(shop_name, shop_phone)
        self.show_confirm_dialog("Confirm Delete", "এই বাকি/জমা এন্ট্রিটি মুছে ফেলবেন?", do_del)

    def show_due_khata_screen(self, e=None):
        self.clear_body()
        self.cursor.execute("SELECT shop_name, MAX(COALESCE(shop_phone, '')), SUM(CASE WHEN entry_type='DUE' THEN amount ELSE 0 END) as tot_due, SUM(CASE WHEN entry_type='PAY' THEN amount ELSE 0 END) as tot_pay FROM due_ledger GROUP BY shop_name ORDER BY (tot_due - tot_pay) DESC, shop_name ASC")
        shop_rows = self.cursor.fetchall()
        total_market_due = sum(max(0.0, (r[2] or 0.0) - (r[3] or 0.0)) for r in shop_rows)
        active_due_shops = sum(1 for r in shop_rows if ((r[2] or 0.0) - (r[3] or 0.0)) > 0)

        top_nav = ft.Container(padding=ft.padding.symmetric(horizontal=15, vertical=7), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=8, controls=[self._back_btn(self.show_home_screen), ft.Text("Due Khata", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True, text_align=ft.TextAlign.CENTER), ft.IconButton(icon=ft.Icons.MENU_BOOK_ROUNDED, icon_color="white", bgcolor=self.theme["DANGER"], icon_size=20, tooltip="বাকি / জমা এন্ট্রি", on_click=lambda e: self.open_due_entry_dialog("DUE"))]))
        summary_strip = ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=ft.padding.symmetric(horizontal=14, vertical=10), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1.5, self.theme["DANGER"]), border_radius=8, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=1, controls=[ft.Text("মোট মার্কেট পাওনা (Total Due)", size=11, color=self.theme["TEXT_MUTED"]), ft.Text(f"৳ {total_market_due:,.0f}", size=18, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"])]), ft.Text(f"{active_due_shops} টি দোকানে বাকি", size=12, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"])]))

        self.frozen_top.controls.extend([top_nav, summary_strip, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        if not shop_rows:
            self.body_area.controls.append(self._empty_state_card(ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, "বাকি খাতায় কোনো হিসাব নেই", "উপরের লাল খাতা আইকন বাটনে চেপে দোকানের বাকি বা জমা এন্ট্রি দিন।"))
            self.page.update()
            return

        for sname, sphone, t_due, t_pay in shop_rows:
            bal = max(0.0, (t_due or 0.0) - (t_pay or 0.0))
            self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=ft.padding.symmetric(horizontal=10, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=8, on_click=lambda e, n=sname, p=sphone: self.show_shop_due_history(n, p), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[self._shop_avatar(sname, size=34), ft.Column(spacing=1, expand=True, controls=[ft.Text(sname, size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"বাকি: ৳{bal:,.0f}" if bal > 0 else "পরিশোধিত (Paid)", size=12, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"] if bal > 0 else self.theme["ACCENT"])]), ft.Container(padding=ft.padding.symmetric(horizontal=10, vertical=6), border_radius=6, bgcolor=self.theme["ACCENT"], on_click=lambda e, n=sname, p=sphone: self.open_due_entry_dialog("PAY", n, p), content=ft.Text("জমা", color="white", size=11, weight=ft.FontWeight.BOLD))])))
        self.page.update()
