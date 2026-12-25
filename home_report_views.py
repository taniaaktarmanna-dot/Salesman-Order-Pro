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
            padding=ft.padding.only(left=15, right=15, top=6, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=1,
                        controls=[
                            ft.Text(
                                "Dashboard",
                                size=21,
                                weight=ft.FontWeight.W_800,
                                color="#F8FAFC" if self.is_dark_mode else "#0F172A",
                            ),
                            ft.Text(f"Date: {today}", size=11, color=self.theme["TEXT_MUTED"]),
                        ],
                    ),
                    ft.Row(
                        spacing=2,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.LIGHT_MODE_OUTLINED if self.is_dark_mode else ft.Icons.DARK_MODE_OUTLINED,
                                icon_color="#FBBF24" if self.is_dark_mode else "#1E3A8A",
                                icon_size=22,
                                tooltip="Theme",
                                on_click=self.toggle_dark_mode,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.SETTINGS_OUTLINED,
                                icon_color="#60A5FA" if self.is_dark_mode else "#1E3A8A",
                                icon_size=22,
                                tooltip="Admin Settings",
                                on_click=self.open_settings_dialog,
                            ),
                        ],
                    ),
                ],
            ),
        )
        self.cursor.execute("SELECT COALESCE(SUM(total_price), 0), COALESCE(SUM(quantity), 0), COUNT(DISTINCT product_name) FROM orders WHERE order_date=?", (today,))
        t_sub, t_pcs, t_sku = self.cursor.fetchone()
        self.cursor.execute("SELECT COALESCE(SUM(d), 0) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM orders WHERE order_date=? GROUP BY shop_name)", (today,))
        today_ordered = max(0.0, t_sub - self.cursor.fetchone()[0])

        self.cursor.execute("SELECT COALESCE(SUM(total_price), 0) FROM delivered_orders WHERE order_date LIKE ?", (f"{cur_month}%",))
        m_sub = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT COALESCE(SUM(d), 0) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM delivered_orders WHERE order_date LIKE ? GROUP BY shop_name, order_date)", (f"{cur_month}%",))
        total_sales = max(0.0, m_sub - self.cursor.fetchone()[0])

        monthly_target = self.get_monthly_total_target()
        rem_days = self.get_remaining_working_days()
        rem_target = max(0.0, monthly_target - total_sales)
        daily_target = rem_target / rem_days if rem_target > 0 else 0.0
        daily_pct = min(1.0, today_ordered / daily_target) if daily_target > 0 else 0.0
        month_pct = min(1.0, total_sales / monthly_target) if monthly_target > 0 else 0.0

        self.cursor.execute("SELECT product_name, SUM(quantity) as q FROM orders WHERE order_date=? GROUP BY product_name ORDER BY q DESC LIMIT 1", (today,))
        top_row = self.cursor.fetchone()
        top_item_str = f"{top_row[0]} ({top_row[1]} pcs)" if top_row else "None"

        self.cursor.execute("SELECT shop_name FROM orders WHERE order_date=? ORDER BY id DESC LIMIT 1", (today,))
        last_shop_row = self.cursor.fetchone()
        if last_shop_row:
            l_shop = last_shop_row[0]
            self.cursor.execute("SELECT COALESCE(SUM(total_price), 0), MAX(COALESCE(discount, 0)) FROM orders WHERE order_date=? AND shop_name=?", (today, l_shop))
            l_sub, l_disc = self.cursor.fetchone()
            l_net = max(0.0, (l_sub or 0.0) - (l_disc or 0.0))
            last_shop_str = f"{l_shop} (৳{l_net:,.0f})"
        else:
            last_shop_str = "No orders yet"
        def stat_card(title, val_txt, val_col, icon_name, icon_fg, bg_l, bg_d):
            return ft.Container(
                expand=True,
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=12,
                padding=ft.padding.symmetric(horizontal=9, vertical=8),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                    controls=[
                        ft.Column(
                            spacing=2,
                            expand=True,
                            controls=[
                                ft.Text(title, size=10.5, weight=ft.FontWeight.W_600, color=self.theme["TEXT_MUTED"]),
                                ft.Text(val_txt, size=13.5, weight=ft.FontWeight.BOLD, color=val_col, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ],
                        ),
                        ft.Container(
                            width=28,
                            height=28,
                            border_radius=8,
                            bgcolor=bg_d if self.is_dark_mode else bg_l,
                            alignment=ft.alignment.center,
                            content=ft.Icon(icon_name, size=15, color=icon_fg),
                        ),
                    ],
                ),
            )
        def target_bar_card(label_txt, cur_v, tgt_v, pct_v, bar_col, pill_bg_l, pill_bg_d):
            pct_int = int(round(pct_v * 100))
            return ft.Container(
                padding=ft.padding.symmetric(horizontal=11, vertical=7),
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=10,
                content=ft.Column(
                    spacing=5,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(f"{label_txt}: ৳ {cur_v:,.0f} / ৳ {tgt_v:,.0f}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                                ft.Container(
                                    width=44,
                                    padding=ft.padding.symmetric(vertical=2),
                                    border_radius=8,
                                    alignment=ft.alignment.center,
                                    bgcolor=pill_bg_d if self.is_dark_mode else pill_bg_l,
                                    content=ft.Text(f"{pct_int}%", size=10.5, weight=ft.FontWeight.BOLD, color=bar_col),
                                ),
                            ],
                        ),
                        ft.ProgressBar(value=pct_v, height=6.5, border_radius=6, color=bar_col, bgcolor=self.theme["BTN_NEUTRAL"]),
                    ],
                ),
            )
        highlights_card = ft.Container(
            padding=ft.padding.symmetric(horizontal=12, vertical=8),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=10,
            content=ft.Column(
                tight=True,
                spacing=4,
                controls=[
                    ft.Row(
                        spacing=5,
                        controls=[
                            ft.Icon(ft.Icons.AUTO_AWESOME_ROUNDED, size=15, color=self.theme["SECONDARY"]),
                            ft.Text("Quick Highlights", size=12, weight=ft.FontWeight.BOLD, color="#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]),
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("• Top Item Today →", size=10.5, weight=ft.FontWeight.W_600, color=self.theme["TEXT_MUTED"]),
                            ft.Text(top_item_str, size=11, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ],
                    ),
                    ft.Row(
                        spacing=4,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("• Last Order Shop →", size=10.5, weight=ft.FontWeight.W_600, color=self.theme["TEXT_MUTED"]),
                            ft.Text(last_shop_str, size=11, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"], expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ],
                    ),
                ],
            ),
        )

        btn_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        btn_fg = "#60A5FA" if self.is_dark_mode else "#1D4ED8"
        new_order_btn = ft.Container(
            height=42,
            bgcolor=btn_bg,
            border=ft.border.all(1.5, btn_fg),
            border_radius=10,
            alignment=ft.alignment.center,
            on_click=self.show_order_screen,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=7,
                controls=[
                    ft.Icon(ft.Icons.ADD_SHOPPING_CART_ROUNDED, color=btn_fg, size=19),
                    ft.Text("Take New Order", color=btn_fg, size=14, weight=ft.FontWeight.BOLD),
                ],
            ),
        )
        top_section = ft.Container(
            padding=ft.padding.symmetric(horizontal=15),
            content=ft.Column(
                spacing=7,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            stat_card("Today's Ordered", f"৳ {today_ordered:,.0f}", self.theme["SECONDARY"], ft.Icons.RECEIPT_LONG_ROUNDED, "#2563EB", "#DBEAFE", "#1E3A8A"),
                            stat_card("Total Sales", f"৳ {total_sales:,.0f}", self.theme["ACCENT"], ft.Icons.TRENDING_UP_ROUNDED, "#059669", "#D1FAE5", "#064E3B"),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            stat_card("Today's SKU", f"{t_pcs} pcs ({t_sku})", "#D97706", ft.Icons.SHOPPING_BAG_ROUNDED, "#D97706", "#FEF3C7", "#451A03"),
                            stat_card("Total Target", f"৳ {monthly_target:,.0f}", self.theme["TEXT_DARK"], ft.Icons.TRACK_CHANGES_ROUNDED, "#4F46E5", "#E0E7FF", "#1E1B4B"),
                        ],
                    ),
                    target_bar_card("Today's Target", today_ordered, daily_target, daily_pct, self.theme["ACCENT"], "#D1FAE5", "#064E3B"),
                    target_bar_card("Monthly Target", total_sales, monthly_target, month_pct, self.theme["SECONDARY"], "#DBEAFE", "#1E3A8A"),
                    highlights_card,
                    new_order_btn,
                ],
            ),
        )
        def nav_tile(title, subtitle, icon_name, fg_col, bg_l, bg_d, click_fn):
            return ft.Container(
                expand=True,
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=12,
                padding=ft.padding.symmetric(horizontal=8, vertical=10),
                alignment=ft.alignment.center,
                on_click=click_fn,
                content=ft.Column(
                    spacing=4,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=34,
                            height=34,
                            border_radius=9,
                            bgcolor=bg_d if self.is_dark_mode else bg_l,
                            alignment=ft.alignment.center,
                            content=ft.Icon(icon_name, size=18, color=fg_col),
                        ),
                        ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], text_align=ft.TextAlign.CENTER, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(subtitle, size=10.5, color=self.theme["TEXT_MUTED"], text_align=ft.TextAlign.CENTER, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ],
                ),
            )
        menu_grid = ft.Container(
            expand=True,
            padding=ft.padding.only(left=15, right=15, top=8, bottom=10),
            content=ft.Column(
                expand=True,
                spacing=8,
                controls=[
                    ft.Row(
                        expand=True,
                        spacing=8,
                        controls=[
                            nav_tile("Manage Shops", "Add & edit shops", ft.Icons.STORE_MALL_DIRECTORY_ROUNDED, "#2563EB", "#DBEAFE", "#1E3A8A", self.show_manage_shops_screen),
                            nav_tile("Manage Products", "Prices & categories", ft.Icons.CATEGORY_ROUNDED, "#059669", "#D1FAE5", "#064E3B", self.show_manage_products_screen),
                        ],
                    ),
                    ft.Row(
                        expand=True,
                        spacing=8,
                        controls=[
                            nav_tile("Monthly Report", "Sales & profit stats", ft.Icons.BAR_CHART_ROUNDED, "#7C3AED", "#EDE9FE", "#2E1065", lambda e: self.show_monthly_report_screen()),
                            nav_tile("Due Khata", "Track shop dues", ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, "#DC2626", "#FEE2E2", "#450A0A", self.show_due_khata_screen),
                        ],
                    ),
                ],
            ),
        )

        self.body_area.controls.append(
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    hdr,
                    top_section,
                    menu_grid,
                ],
            )
        )
        self.page.update()
    def show_monthly_report_screen(self, selected_month=None, active_tab=None):
        if isinstance(selected_month, str):
            self.report_filter_month = selected_month
        if active_tab in ("products", "shops"):
            self.report_active_tab = active_tab

        self.clear_body()
        target_month = self.report_filter_month
        cur_tab = getattr(self, "report_active_tab", "products")

        self.cursor.execute("SELECT COUNT(DISTINCT order_date), COUNT(DISTINCT shop_name), COALESCE(SUM(quantity), 0), COALESCE(SUM(total_price), 0) FROM delivered_orders WHERE order_date LIKE ?", (f"{target_month}%",))
        active_days, total_shops, total_qty, gross_sales = self.cursor.fetchone()
        self.cursor.execute("SELECT COALESCE(SUM(d), 0) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM delivered_orders WHERE order_date LIKE ? GROUP BY shop_name, order_date)", (f"{target_month}%",))
        total_disc = self.cursor.fetchone()[0]
        net_sales = max(0.0, gross_sales - total_disc)

        cost_map = {r[1]: (r[4] or 0.0) for r in self.cached_products}
        cat_map = {r[1]: (r[3] or "Other") for r in self.cached_products}
        self.cursor.execute("SELECT product_name, COALESCE(SUM(quantity), 0) FROM delivered_orders WHERE order_date LIKE ? GROUP BY product_name", (f"{target_month}%",))
        total_cost = sum(q * cost_map.get(p, 0.0) for p, q in self.cursor.fetchall())
        net_profit = net_sales - total_cost

        self.cursor.execute("SELECT product_name, SUM(quantity) as t_qty, SUM(total_price) as t_amt FROM delivered_orders WHERE order_date LIKE ? GROUP BY product_name ORDER BY t_qty DESC", (f"{target_month}%",))
        prod_rows = self.cursor.fetchall()

        self.cursor.execute("""
            SELECT shop_name, COUNT(DISTINCT order_date), SUM(quantity),
                   SUM(total_price) - COALESCE((SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM delivered_orders d2 WHERE d2.order_date LIKE ? AND d2.shop_name = delivered_orders.shop_name GROUP BY d2.order_date)), 0) as net_s
            FROM delivered_orders WHERE order_date LIKE ? GROUP BY shop_name ORDER BY net_s DESC
        """, (f"{target_month}%", f"{target_month}%"))
        shop_rows = self.cursor.fetchall()

        def print_monthly_report(e=None):
            if not prod_rows:
                self.show_snack(f"No delivered orders found in {target_month}!", is_error=True)
                return
            lines = ["================================", "EasyOrder", f"MONTHLY SALES REPORT ({target_month})", f"Active Days: {active_days} | Shops: {total_shops}", f"Total Qty: {total_qty} pcs", f"Gross Sales: Tk.{gross_sales:,.0f}", f"Discount: -Tk.{total_disc:,.0f}", f"Net Sales: Tk.{net_sales:,.0f}", f"Est. Net Profit: Tk.{net_profit:,.0f}", "--------------------------------", "PRODUCT-WISE SALES:"]
            for idx, (pname, qty, amt) in enumerate(prod_rows, 1):
                lines.append(f"{idx}. {pname}: {qty} pcs (Tk.{amt:,.0f})")
            lines.append("--------------------------------")
            lines.append("SHOP-WISE SALES:")
            for idx, (sname, d_cnt, s_qty, s_net) in enumerate(shop_rows, 1):
                lines.append(f"{idx}. {sname}: {d_cnt}d, {s_qty}pcs (Tk.{max(0.0, s_net):,.0f})")
            lines.append("================================\n\n\n")
            self.send_to_bluetooth_printer("\n".join(lines), title="Monthly Report")
        cal_bg = "#1E3A8A" if self.is_dark_mode else "#E0F2FE"
        cal_fg = "#38BDF8" if self.is_dark_mode else "#0284C7"
        prt_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        prt_fg = "#93C5FD" if self.is_dark_mode else self.theme["PRIMARY"]

        top_bar = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Monthly Report", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Row(
                        spacing=6,
                        controls=[
                            ft.Container(width=34, height=34, border_radius=9, bgcolor=cal_bg, alignment=ft.alignment.center, tooltip=f"Select Month ({target_month})", on_click=lambda e, m=target_month: self.open_month_picker(m, lambda nm: self.show_monthly_report_screen(nm, cur_tab)), content=ft.Icon(ft.Icons.CALENDAR_MONTH_ROUNDED, color=cal_fg, size=18)),
                            ft.Container(width=34, height=34, border_radius=9, bgcolor=prt_bg, alignment=ft.alignment.center, tooltip="Print Monthly Report", on_click=print_monthly_report, content=ft.Icon(ft.Icons.PRINT_ROUNDED, color=prt_fg, size=18)),
                        ],
                    ),
                ],
            ),
        )

        def mini_stat(lbl, val, col):
            pill_bg = "#0F172A" if self.is_dark_mode else "#F8FAFC"
            return ft.Container(
                expand=True,
                bgcolor=pill_bg,
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=8,
                padding=ft.padding.symmetric(horizontal=4, vertical=4),
                content=ft.Column(
                    spacing=1,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(lbl, size=9.5, color=self.theme["TEXT_MUTED"]),
                        ft.Text(val, size=11, weight=ft.FontWeight.BOLD, color=col, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ],
                ),
            )

        summary_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=11,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.5, "#8B5CF6"),
            border_radius=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    ft.Text("Net Monthly Sales", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_MUTED"]),
                                    ft.Text(f"Month: {target_month}", size=10, color="#8B5CF6", weight=ft.FontWeight.W_600),
                                    ft.Text(f"Gross: ৳{gross_sales:,.0f} • Disc: ৳{total_disc:,.0f}", size=9.5, color=self.theme["TEXT_MUTED"]),
                                ],
                            ),
                            ft.Text(f"৳ {net_sales:,.0f}", size=20, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                        ],
                    ),
                    ft.Row(
                        spacing=5,
                        controls=[
                            mini_stat("Days", str(active_days), self.theme["TEXT_DARK"]),
                            mini_stat("Shops", str(total_shops), self.theme["SECONDARY"]),
                            mini_stat("Qty", str(total_qty), "#D97706"),
                            mini_stat("Profit", f"৳{net_profit:,.0f}", self.theme["ACCENT"] if net_profit >= 0 else self.theme["DANGER"]),
                        ],
                    ),
                ],
            ),
        )
        inactive_tab_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        inactive_tab_fg = "#93C5FD" if self.is_dark_mode else "#1E3A8A"
        tab_bar = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=3,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=10,
            content=ft.Row(
                spacing=4,
                controls=[
                    ft.Container(expand=True, padding=ft.padding.symmetric(vertical=7), border_radius=8, bgcolor=self.theme["PRIMARY"] if cur_tab == "products" else inactive_tab_bg, alignment=ft.alignment.center, on_click=lambda e: self.show_monthly_report_screen(target_month, "products"), content=ft.Text("Total Sales Products", size=11.5, weight=ft.FontWeight.BOLD, color="white" if cur_tab == "products" else inactive_tab_fg)),
                    ft.Container(expand=True, padding=ft.padding.symmetric(vertical=7), border_radius=8, bgcolor=self.theme["PRIMARY"] if cur_tab == "shops" else inactive_tab_bg, alignment=ft.alignment.center, on_click=lambda e: self.show_monthly_report_screen(target_month, "shops"), content=ft.Text("Total Orders Shop", size=11.5, weight=ft.FontWeight.BOLD, color="white" if cur_tab == "shops" else inactive_tab_fg)),
                ],
            ),
        )

        search_q = [""]
        sort_by = ["qty"]
        sel_cat = ["All"]
        all_cats = sorted(list({cat_map.get(r[0], "Other") for r in prod_rows}))

        sort_lbl = ft.Text("Sort: Qty ↓", size=11, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"])
        sort_btn = ft.Container(
            height=32,
            padding=ft.padding.symmetric(horizontal=9),
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["SECONDARY"]),
            border_radius=8,
            alignment=ft.alignment.center,
            content=sort_lbl,
        )
        cat_chips_row = ft.Row(spacing=5, scroll=ft.ScrollMode.AUTO)

        def rank_pill(idx):
            colors = {1: ("#D97706", "#FEF3C7"), 2: ("#475569", "#E2E8F0"), 3: ("#B45309", "#FFEDD5")}
            fg, bg = colors.get(idx, (self.theme["TEXT_MUTED"], self.theme["BG_COLOR"]))
            return ft.Container(width=24, height=24, border_radius=7, bgcolor=bg, alignment=ft.alignment.center, content=ft.Text(str(idx), size=11, weight=ft.FontWeight.BOLD, color=fg))
        def rebuild_cat_chips():
            cat_chips_row.controls.clear()
            if cur_tab != "products" or not all_cats:
                return
            for cname in ["All"] + all_cats:
                is_s = cname == sel_cat[0]
                cat_chips_row.controls.append(
                    ft.Container(
                        padding=ft.padding.symmetric(horizontal=9, vertical=4),
                        border_radius=12,
                        bgcolor=self.theme["SECONDARY"] if is_s else self.theme["BTN_NEUTRAL"],
                        on_click=lambda ev, c=cname: pick_cat(c),
                        content=ft.Text(cname, size=10.5, weight=ft.FontWeight.BOLD, color="white" if is_s else self.theme["TEXT_DARK"]),
                    )
                )

        def pick_cat(cname):
            sel_cat[0] = cname
            rebuild_cat_chips()
            render_report_list(update_ui=True)

        def toggle_sort(ev):
            sort_by[0] = "amt" if sort_by[0] == "qty" else "qty"
            sort_lbl.value = "Sort: ৳ ↓" if sort_by[0] == "amt" else "Sort: Qty ↓"
            render_report_list(update_ui=True)

        sort_btn.on_click = toggle_sort

        def render_report_list(update_ui=False):
            q = search_q[0].strip().lower()
            self.body_area.controls.clear()
            if cur_tab == "products":
                items = [
                    r for r in prod_rows
                    if (sel_cat[0] == "All" or cat_map.get(r[0], "Other") == sel_cat[0])
                    and (not q or q in r[0].lower() or q in cat_map.get(r[0], "").lower())
                ]
                items.sort(key=lambda x: x[2] if sort_by[0] == "amt" else x[1], reverse=True)
                if not items:
                    self.body_area.controls.append(self._empty_state_card(ft.Icons.BAR_CHART_ROUNDED, "No Matching Products" if (q or sel_cat[0] != "All") else f"No Delivered Sales in {target_month}", "Try clearing filters or confirm delivery from Orders screen."))
                else:
                    denom = gross_sales if gross_sales > 0 else 1.0
                    for idx, (pname, qty, amt) in enumerate(items, 1):
                        p_cat = cat_map.get(pname, "Other")
                        p_profit = (amt or 0.0) - ((qty or 0) * cost_map.get(pname, 0.0))
                        share_pct = min(1.0, max(0.0, (amt or 0.0) / denom))
                        share_int = int(round(share_pct * 100))
                        prof_col = self.theme["ACCENT"] if p_profit >= 0 else self.theme["DANGER"]
                        self.body_area.controls.append(
                            ft.Container(
                                margin=ft.margin.symmetric(horizontal=15, vertical=3),
                                padding=ft.padding.symmetric(horizontal=10, vertical=8),
                                bgcolor=self.theme["CARD_BG"],
                                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                                border_radius=10,
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=8,
                                    controls=[
                                        rank_pill(idx),
                                        ft.Column(
                                            spacing=3,
                                            expand=True,
                                            controls=[
                                                ft.Text(pname, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                                ft.Text(f"{p_cat} • {share_int}% share", size=9.5, color=self.theme["TEXT_MUTED"]),
                                                ft.ProgressBar(value=share_pct, height=4, border_radius=4, color=self.theme["SECONDARY"], bgcolor=self.theme["BTN_NEUTRAL"]),
                                            ],
                                        ),
                                        ft.Column(
                                            spacing=1,
                                            horizontal_alignment=ft.CrossAxisAlignment.END,
                                            controls=[
                                                ft.Text(f"{qty} pcs | ৳{amt:,.0f}", size=12, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                                                ft.Text(f"Profit: ৳{p_profit:,.0f}", size=10, weight=ft.FontWeight.W_600, color=prof_col),
                                            ],
                                        ),
                                    ],
                                ),
                            )
                        )
            else:
                items = [r for r in shop_rows if not q or q in r[0].lower()]
                items.sort(key=lambda x: (x[3] or 0.0) if sort_by[0] == "amt" else (x[2] or 0), reverse=True)
                if not items:
                    self.body_area.controls.append(self._empty_state_card(ft.Icons.STORE_ROUNDED, "No Matching Shops" if q else f"No Shop Sales in {target_month}", "Delivered shop orders will appear ranked here."))
                else:
                    for idx, (sname, d_cnt, s_qty, s_net) in enumerate(items, 1):
                        self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=ft.padding.symmetric(horizontal=10, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=10, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=8, controls=[rank_pill(idx), self._shop_avatar(sname, size=30), ft.Column(spacing=1, expand=True, controls=[ft.Text(sname, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"{d_cnt} orders • {s_qty} pcs", size=10.5, color=self.theme["TEXT_MUTED"])]), ft.Text(f"৳ {max(0.0, s_net):,.0f}", size=13, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])])))
            if update_ui:
                self.page.update()

        def on_report_search(ev):
            search_q[0] = ev.control.value
            render_report_list(update_ui=True)

        rep_search_tf = ft.TextField(hint_text="Search product..." if cur_tab == "products" else "Search shop...", prefix_icon=ft.Icons.SEARCH, bgcolor=self.theme["CARD_BG"], border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=11.5, height=32, expand=True, content_padding=ft.padding.symmetric(horizontal=8, vertical=0), on_change=on_report_search)
        filter_box = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=3),
            content=ft.Column(
                spacing=5,
                controls=[
                    ft.Row(spacing=6, controls=[rep_search_tf, sort_btn]),
                    cat_chips_row if (cur_tab == "products" and all_cats) else ft.Container(),
                ],
            ),
        )
        rebuild_cat_chips()
        self.frozen_top.controls.extend([top_bar, summary_card, tab_bar, filter_box, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        render_report_list(update_ui=False)
        self.page.update()
    def open_due_entry_dialog(self, default_type="DUE", preset_shop="", preset_phone="", preset_amount="", preset_note="", lock_shop=False):
        sel_type = [default_type]
        is_busy = [False]
        field_fill = "#0F172A" if self.is_dark_mode else "#F8FAFC"
        tf_shop = ft.TextField(hint_text="SHOP NAME", value=preset_shop, read_only=lock_shop, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        tf_amt = ft.TextField(hint_text="Amount (৳) *", value=preset_amount, keyboard_type=ft.KeyboardType.NUMBER, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=13, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        tf_note = ft.TextField(hint_text="Note (যেমন: চাল ও তেলের বাকি)", value=preset_note, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        suggest_box = ft.Column(spacing=2)

        def on_shop_type(ev):
            if lock_shop:
                return
            q = ev.control.value.strip().lower()
            suggest_box.controls.clear()
            if q:
                for r in [x for x in self.cached_shops if q in x[1].lower()][:3]:
                    suggest_box.controls.append(ft.Container(padding=6, bgcolor=self.theme["STRIP_BG"], border_radius=6, on_click=lambda e, n=r[1]: pick_s(n), content=ft.Text(f"→ {r[1]}", size=11, weight=ft.FontWeight.BOLD, color=self.theme["PRIMARY"])))
            self.page.update()

        def pick_s(n):
            tf_shop.value = n
            suggest_box.controls.clear()
            self.page.update()

        tf_shop.on_change = on_shop_type
        btn_due = ft.Container(expand=True, height=36, border_radius=8, alignment=ft.alignment.center, content=ft.Text("+ বাকি (Due)", size=12, weight=ft.FontWeight.BOLD))
        btn_paid = ft.Container(expand=True, height=36, border_radius=8, alignment=ft.alignment.center, content=ft.Text("- জমা (Receive)", size=12, weight=ft.FontWeight.BOLD))

        def sync_type_btns(update_ui=True):
            is_d = sel_type[0] == "DUE"
            btn_due.bgcolor = self.theme["DANGER"] if is_d else self.theme["BTN_NEUTRAL"]
            btn_due.content.color = "white" if is_d else self.theme["TEXT_DARK"]
            btn_paid.bgcolor = self.theme["ACCENT"] if not is_d else self.theme["BTN_NEUTRAL"]
            btn_paid.content.color = "white" if not is_d else self.theme["TEXT_DARK"]
            if update_ui:
                self.page.update()

        btn_due.on_click = lambda e: (sel_type.__setitem__(0, "DUE"), sync_type_btns())
        btn_paid.on_click = lambda e: (sel_type.__setitem__(0, "PAID"), sync_type_btns())
        sync_type_btns(update_ui=False)

        def save_entry(ev):
            if is_busy[0]:
                return
            sname, amt_s, note_s = tf_shop.value.strip(), tf_amt.value.strip(), tf_note.value.strip()
            if not sname or not amt_s:
                self.show_snack("দোকানের নাম ও টাকার পরিমাণ লিখুন!", is_error=True)
                return
            try:
                val = float(amt_s)
                if val <= 0:
                    raise ValueError()
            except ValueError:
                self.show_snack("সঠিক টাকার পরিমাণ লিখুন!", is_error=True)
                return
            is_busy[0] = True
            sphone = preset_phone
            if not sphone:
                for r in self.cached_shops:
                    if r[1].lower() == sname.lower() and r[2]:
                        sphone = r[2]
                        break
            today = datetime.now().strftime("%Y-%m-%d")
            self.cursor.execute("INSERT INTO due_ledger (shop_name, shop_phone, entry_type, amount, note, entry_date) VALUES (?, ?, ?, ?, ?, ?)", (sname, sphone, sel_type[0], val, note_s, today))
            self.conn.commit()
            self._close_dialog(dlg, update_ui=False)
            self.show_due_khata_screen()
            self.show_snack("বাকি এন্ট্রি সেভ হয়েছে!" if sel_type[0] == "DUE" else "জমা এন্ট্রি সেভ হয়েছে!")

        def close_dlg(ev):
            self._close_dialog(dlg)

        save_btn = ft.Container(height=36, padding=ft.padding.symmetric(horizontal=18), bgcolor=self.theme["PRIMARY"], border_radius=8, alignment=ft.alignment.center, on_click=save_entry, content=ft.Text("Save", color="white", size=13, weight=ft.FontWeight.BOLD))
        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=14, bottom=6),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=6),
            actions_padding=ft.padding.only(left=16, right=16, top=6, bottom=12),
            title=ft.Row(spacing=6, controls=[ft.Icon(ft.Icons.EDIT_NOTE_ROUNDED, color=self.theme["PRIMARY"], size=22), ft.Text("বাকি / জমা এন্ট্রি", size=16, weight=ft.FontWeight.BOLD)]),
            content=ft.Column(tight=True, width=285, spacing=8, controls=[ft.Row(spacing=6, controls=[btn_due, btn_paid]), tf_shop, suggest_box, tf_amt, tf_note]),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), save_btn],
        )
        self._open_overlay(dlg)
    def show_due_khata_screen(self, e=None):
        self.clear_body()
        self.cursor.execute("SELECT shop_name, MAX(COALESCE(shop_phone, '')), SUM(CASE WHEN entry_type='DUE' THEN amount ELSE 0 END) as tot_due, SUM(CASE WHEN entry_type='PAID' THEN amount ELSE 0 END) as tot_paid FROM due_ledger GROUP BY shop_name ORDER BY (tot_due - tot_paid) DESC, MAX(id) DESC")
        rows = self.cursor.fetchall()
        total_market_due = sum(max(0.0, (r[2] or 0.0) - (r[3] or 0.0)) for r in rows)
        due_shops_count = sum(1 for r in rows if ((r[2] or 0.0) - (r[3] or 0.0)) > 0.5)

        add_bg = "#450A0A" if self.is_dark_mode else "#FEE2E2"
        top_bar = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._back_btn(self.show_home_screen),
                    ft.Text("Due Khata", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                    ft.Container(width=34, height=34, border_radius=9, bgcolor=add_bg, alignment=ft.alignment.center, tooltip="নতুন বাকি এন্ট্রি", on_click=lambda ev: self.open_due_entry_dialog("DUE"), content=ft.Icon(ft.Icons.POST_ADD_ROUNDED, color=self.theme["DANGER"], size=20)),
                ],
            ),
        )
        pill_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        pill_fg = "#93C5FD" if self.is_dark_mode else self.theme["PRIMARY"]
        wallet_bg = "#450A0A" if self.is_dark_mode else "#FEE2E2"
        summary_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=12,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.5, self.theme["DANGER"]),
            border_radius=12,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Container(width=42, height=42, border_radius=11, bgcolor=wallet_bg, alignment=ft.alignment.center, content=ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, color=self.theme["DANGER"], size=22)),
                    ft.Column(spacing=2, expand=True, controls=[ft.Text("মোট মার্কেট পাওনা (Total Due)", size=11, weight=ft.FontWeight.W_600, color=self.theme["TEXT_MUTED"]), ft.Text(f"৳ {total_market_due:,.0f}", size=21, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"])]),
                    ft.Container(padding=ft.padding.symmetric(horizontal=9, vertical=4), border_radius=12, bgcolor=pill_bg, content=ft.Text(f"{due_shops_count} টি দোকানে বাকি", size=10.5, weight=ft.FontWeight.BOLD, color=pill_fg)),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_bar, summary_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        if not rows:
            self.body_area.controls.append(self._empty_state_card(ft.Icons.MENU_BOOK_ROUNDED, "কোনো বাকি খাতা নেই", "উপরের লাল আইকনে চাপ দিয়ে অথবা অর্ডার মেমো থেকে বাকি যুক্ত করুন।"))
            self.page.update()
            return

        rec_bg = "#064E3B" if self.is_dark_mode else "#D1FAE5"
        for sname, sphone, t_due, t_paid in rows:
            bal = (t_due or 0.0) - (t_paid or 0.0)
            is_clear = bal <= 0.5
            bal_txt = "পরিশোধিত (Clear)" if is_clear else f"বাকি: ৳ {bal:,.0f}"
            sub_txt = f"মোট বাকি: ৳{t_due:,.0f} • জমা: ৳{t_paid:,.0f}"
            self.body_area.controls.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=10, vertical=9),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=10,
                    on_click=lambda ev, s=sname, p=sphone: self.show_shop_due_history(s, p),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        spacing=8,
                        controls=[
                            self._shop_avatar(sname, size=36),
                            ft.Column(spacing=2, expand=True, controls=[ft.Text(sname, size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(bal_txt, size=12, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"] if is_clear else self.theme["DANGER"]), ft.Text(sub_txt, size=10, color=self.theme["TEXT_MUTED"])]),
                            ft.Container(
                                bgcolor=rec_bg,
                                border=ft.border.all(1, self.theme["ACCENT"]),
                                border_radius=8,
                                padding=ft.padding.symmetric(horizontal=10, vertical=6),
                                on_click=lambda ev, s=sname, p=sphone, b=max(0.0, bal): self.open_due_entry_dialog("PAID", preset_shop=s, preset_phone=p, preset_amount=f"{b:g}" if b > 0 else "", lock_shop=True),
                                content=ft.Row(spacing=3, controls=[ft.Icon(ft.Icons.ADD_CARD_ROUNDED, color=self.theme["ACCENT"], size=14), ft.Text("জমা", color=self.theme["ACCENT"], size=11.5, weight=ft.FontWeight.BOLD)]),
                            ),
                        ],
                    ),
                )
            )
        self.page.update()
    def show_shop_due_history(self, shop_name, shop_phone=""):
        self.clear_body()
        self.cursor.execute("SELECT id, entry_type, amount, note, entry_date FROM due_ledger WHERE shop_name=? ORDER BY id DESC", (shop_name,))
        entries = self.cursor.fetchall()
        tot_due = sum(r[2] for r in entries if r[1] == "DUE")
        tot_paid = sum(r[2] for r in entries if r[1] == "PAID")
        bal = max(0.0, tot_due - tot_paid)

        def print_due_statement(e=None):
            lines = ["================================", "EasyOrder", "DUE KHATA STATEMENT", f"Shop: {shop_name}", f"Phone: {shop_phone or 'N/A'}", "--------------------------------", f"Total Due:  Tk.{tot_due:,.0f}", f"Total Paid: Tk.{tot_paid:,.0f}", f"NET DUE:    Tk.{bal:,.0f}", "--------------------------------", "RECENT TRANSACTIONS:"]
            for _, etype, amt, note, edate in entries[:15]:
                sign = "+" if etype == "DUE" else "-"
                lines.append(f"{edate} | {sign}Tk.{amt:,.0f} ({note or etype})")
            lines.append("================================\n\n\n")
            self.send_to_bluetooth_printer("\n".join(lines), title="Due Statement")

        def delete_shop_due_account(e=None):
            def do_del():
                self.cursor.execute("DELETE FROM due_ledger WHERE shop_name=?", (shop_name,))
                self.conn.commit()
                self.show_due_khata_screen()
                self.show_snack(f"{shop_name} এর বাকি খাতা মুছে ফেলা হয়েছে!")

            self.show_confirm_dialog("খাতা ডিলিট", f"{shop_name} এর সব বাকি ও জমার হিসাব মুছে ফেলবেন?", do_del)

        call_bg = "#064E3B" if self.is_dark_mode else "#D1FAE5"
        prt_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        prt_fg = "#93C5FD" if self.is_dark_mode else self.theme["PRIMARY"]
        del_bg = "#450A0A" if self.is_dark_mode else "#FEE2E2"
        top_bar = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._back_btn(self.show_due_khata_screen),
                    ft.Row(
                        spacing=6,
                        controls=[
                            ft.Container(width=32, height=32, border_radius=8, bgcolor=call_bg, alignment=ft.alignment.center, tooltip="Call Shop", on_click=lambda e: self._call_shop(shop_phone), content=ft.Icon(ft.Icons.CALL_ROUNDED, color=self.theme["ACCENT"], size=16)),
                            ft.Container(width=32, height=32, border_radius=8, bgcolor=prt_bg, alignment=ft.alignment.center, tooltip="Print Statement", on_click=print_due_statement, content=ft.Icon(ft.Icons.PRINT_ROUNDED, color=prt_fg, size=16)),
                            ft.Container(width=32, height=32, border_radius=8, bgcolor=del_bg, alignment=ft.alignment.center, tooltip="Delete Shop Ledger", on_click=delete_shop_due_account, content=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, color=self.theme["DANGER"], size=17)),
                        ],
                    ),
                ],
            ),
        )

        info_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=4),
            padding=11,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1.2, self.theme["BORDER_COLOR"]),
            border_radius=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self._shop_avatar(shop_name, size=36),
                            ft.Column(spacing=1, expand=True, controls=[ft.Text(shop_name, size=14.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"Phone: {shop_phone or 'N/A'}", size=11, color=self.theme["TEXT_MUTED"])]),
                            ft.Column(spacing=1, horizontal_alignment=ft.CrossAxisAlignment.END, controls=[ft.Text("বর্তমান বাকি", size=10, color=self.theme["TEXT_MUTED"]), ft.Text(f"৳ {bal:,.0f}", size=17, weight=ft.FontWeight.BOLD, color=self.theme["DANGER"] if bal > 0 else self.theme["ACCENT"])]),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(expand=True, height=36, bgcolor=self.theme["DANGER"], border_radius=8, alignment=ft.alignment.center, on_click=lambda e: self.open_due_entry_dialog("DUE", preset_shop=shop_name, preset_phone=shop_phone, lock_shop=True), content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=4, controls=[ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, color="white", size=15), ft.Text("+ বাকি যোগ", color="white", size=12, weight=ft.FontWeight.BOLD)])),
                            ft.Container(expand=True, height=36, bgcolor=self.theme["ACCENT"], border_radius=8, alignment=ft.alignment.center, on_click=lambda e: self.open_due_entry_dialog("PAID", preset_shop=shop_name, preset_phone=shop_phone, preset_amount=f"{bal:g}" if bal > 0 else "", lock_shop=True), content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=4, controls=[ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color="white", size=15), ft.Text("- জমা এন্ট্রি", color="white", size=12, weight=ft.FontWeight.BOLD)])),
                        ],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([top_bar, info_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        for eid, etype, amt, note, edate in entries:
            is_d = etype == "DUE"
            badge_bg = "#450A0A" if (is_d and self.is_dark_mode) else ("#FEE2E2" if is_d else ("#064E3B" if self.is_dark_mode else "#D1FAE5"))
            badge_fg = self.theme["DANGER"] if is_d else self.theme["ACCENT"]
            self.body_area.controls.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=15, vertical=3),
                    padding=ft.padding.symmetric(horizontal=10, vertical=8),
                    bgcolor=self.theme["CARD_BG"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=10,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        spacing=8,
                        controls=[
                            ft.Container(padding=ft.padding.symmetric(horizontal=8, vertical=4), border_radius=6, bgcolor=badge_bg, content=ft.Text("বাকি" if is_d else "জমা", size=11, weight=ft.FontWeight.BOLD, color=badge_fg)),
                            ft.Column(spacing=1, expand=True, controls=[ft.Text(note or ("বাকি এন্ট্রি" if is_d else "নগদ জমা"), size=12.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(edate, size=10.5, color=self.theme["TEXT_MUTED"])]),
                            ft.Text(f"{'+' if is_d else '-'}৳{amt:,.0f}", size=13.5, weight=ft.FontWeight.BOLD, color=badge_fg),
                        ],
                    ),
                )
            )
        self.page.update()
