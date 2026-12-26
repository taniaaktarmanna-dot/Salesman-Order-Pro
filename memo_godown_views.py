import flet as ft
from datetime import datetime


class MemoGodownMixin:
    def _get_pending_delivery_dates(self):
        today_str = datetime.now().strftime("%Y-%m-%d")
        self.cursor.execute(
            """
            SELECT TRIM(o.order_date), COUNT(DISTINCT o.shop_name)
            FROM orders o
            WHERE DATE(TRIM(o.order_date)) < DATE(?)
              AND NOT EXISTS (
                  SELECT 1 FROM delivered_orders d
                  WHERE DATE(TRIM(d.order_date)) = DATE(TRIM(o.order_date))
              )
            GROUP BY DATE(TRIM(o.order_date))
            ORDER BY DATE(TRIM(o.order_date)) ASC
            """,
            (today_str,),
        )
        return self.cursor.fetchall()

    def _open_pending_deliveries_dialog(self, pending_rows):
        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        def jump_to_date(d_str):
            dlg.open = False
            self.show_orders_list_screen(d_str)
        rows_col = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, height=210)
        for p_date, s_cnt in pending_rows:
            rows_col.controls.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=10, vertical=8),
                    bgcolor=self.theme["BG_COLOR"],
                    border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                    border_radius=6,
                    on_click=lambda ev, d=p_date: jump_to_date(d),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Icon(ft.Icons.PENDING_ACTIONS_ROUNDED, size=16, color=self.theme["WARNING"]),
                                    ft.Text(p_date, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                ],
                            ),
                            ft.Text(f"{s_cnt} Shops →", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"]),
                        ],
                    ),
                )
            )

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text(f"Pending Deliveries ({len(pending_rows)})", size=15, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                tight=True,
                width=280,
                spacing=6,
                controls=[
                    ft.Text("যেকোনো তারিখে চাপ দিয়ে ডেলিভারি কনফার্ম করুন:", size=11, color=self.theme["TEXT_MUTED"]),
                    rows_col,
                ],
            ),
            actions=[ft.TextButton("Close", on_click=close_dlg)],
        )
        self._open_overlay(dlg)
    def confirm_day_delivery(self, target_date):
        today_str = datetime.now().strftime("%Y-%m-%d")
        if target_date.strip() >= today_str:
            self.show_snack("আজকের অর্ডার আজকে ডেলিভারি কনফার্ম করা যাবে না! রাত ১২:০০ AM-এর পর থেকে কনফার্ম করতে পারবেন।", is_error=True)
            return

        self.cursor.execute(
            "SELECT shop_name, shop_phone, shop_address, product_name, quantity, total_price, TRIM(order_date), COALESCE(discount, 0) FROM orders WHERE DATE(TRIM(order_date))=DATE(?)",
            (target_date.strip(),),
        )
        rows = self.cursor.fetchall()
        if not rows:
            self.show_snack(f"No orders found on {target_date} to deliver!", is_error=True)
            return

        def do_deliver():
            self.cursor.execute("DELETE FROM delivered_orders WHERE DATE(TRIM(order_date))=DATE(?)", (target_date.strip(),))
            self.cursor.executemany(
                """
                INSERT INTO delivered_orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            self.conn.commit()
            self.show_orders_list_screen(target_date)
            self.show_snack(f"Delivery confirmed for {target_date}! Added to Monthly Sales.")

        self.show_confirm_dialog(
            "Confirm Delivery",
            f"Confirm delivery of all listed orders on {target_date}? This will update Monthly Report & Total Sales.",
            do_deliver,
            yes_color=self.theme["ACCENT"],
        )
    def delete_shop_memo(self, shop_name, target_date):
        def do_del():
            self.cursor.execute("DELETE FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)", (shop_name, target_date.strip()))
            self.conn.commit()
            self.show_orders_list_screen(target_date)
            self.show_snack(f"Memo for {shop_name} deleted!")

        self.show_confirm_dialog(
            "Delete Memo",
            f"Delete entire order memo for {shop_name} on {target_date}?",
            do_del,
        )

    def print_all_memos_for_date(self, target_date):
        self.cursor.execute(
            "SELECT DISTINCT shop_name FROM orders WHERE DATE(TRIM(order_date))=DATE(?) ORDER BY id ASC",
            (target_date.strip(),),
        )
        shops = [r[0] for r in self.cursor.fetchall()]
        if not shops:
            self.show_snack(f"No orders found on {target_date} to print.", is_error=True)
            return

        all_receipts = []
        for sname in shops:
            self.cursor.execute(
                "SELECT product_name, quantity, total_price, shop_phone, shop_address, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)",
                (sname, target_date.strip()),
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
                "EasyOrder",
                f"ORDER MEMO - {target_date}",
                f"Shop: {sname}",
                f"Phone: {s_phone}",
                f"Address: {s_addr}",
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
            self.orders_filter_date = selected_date.strip()

        self.clear_body()
        self.update_nav_bar("Orders")
        target_date = self.orders_filter_date.strip()
        today_str = datetime.now().strftime("%Y-%m-%d")

        self.cursor.execute(
            "SELECT shop_name, SUM(total_price), COUNT(id), MAX(COALESCE(discount, 0)) FROM orders WHERE DATE(TRIM(order_date))=DATE(?) GROUP BY shop_name ORDER BY id DESC",
            (target_date,),
        )
        shops = self.cursor.fetchall()
        day_net_total = sum(max(0.0, (r[1] or 0.0) - (r[3] or 0.0)) for r in shops)
        self.cursor.execute("SELECT COUNT(*) FROM delivered_orders WHERE DATE(TRIM(order_date))=DATE(?)", (target_date,))
        is_delivered = (self.cursor.fetchone()[0] or 0) > 0

        pending_rows = self._get_pending_delivery_dates()
        pending_badge = ft.Container()
        if pending_rows:
            p_bg = "#451A03" if self.is_dark_mode else "#FEF3C7"
            p_fg = "#FBBF24" if self.is_dark_mode else "#B45309"
            pending_badge = ft.Container(
                bgcolor=p_bg,
                border=ft.border.all(1.2, self.theme["WARNING"]),
                border_radius=10,
                padding=ft.padding.symmetric(horizontal=7, vertical=1.5),
                on_click=lambda e, pr=pending_rows: self._open_pending_deliveries_dialog(pr),
                content=ft.Row(
                    spacing=3,
                    controls=[
                        ft.Icon(ft.Icons.SCHEDULE_ROUNDED, size=11, color=p_fg),
                        ft.Text(f"Pending {len(pending_rows)}", size=10, weight=ft.FontWeight.BOLD, color=p_fg),
                    ],
                ),
            )

        day_tot_bg = "#064E3B" if self.is_dark_mode else "#DCFCE7"
        day_tot_pill = ft.Container(
            bgcolor=day_tot_bg,
            border_radius=8,
            padding=ft.padding.symmetric(horizontal=7, vertical=1.5),
            content=ft.Text(f"৳ {day_net_total:,.0f}", size=11, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
        ) if shops else ft.Container()

        if is_delivered:
            deliv_bg = self.theme["ACCENT"]
        elif target_date >= today_str:
            deliv_bg = self.theme["TEXT_MUTED"]
        else:
            deliv_bg = self.theme["WARNING"]
        hdr_bar = ft.Container(
            bgcolor=self.theme["CARD_BG"],
            padding=ft.padding.symmetric(horizontal=14, vertical=8),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Row(
                                spacing=6,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Text(f"Total Orders ({len(shops)})", size=14.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]),
                                    day_tot_pill,
                                ],
                            ),
                            ft.Row(
                                spacing=6,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Text(f"Date: {target_date}", size=11, color=self.theme["TEXT_MUTED"]),
                                    pending_badge,
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=5,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.IconButton(icon=ft.Icons.CALENDAR_TODAY, icon_color="white", bgcolor=self.theme["SECONDARY"], icon_size=16, width=32, height=32, padding=0, tooltip=f"Select Date ({target_date})", on_click=lambda e, d=target_date: self.open_date_picker(d, lambda nd: self.show_orders_list_screen(nd))),
                            ft.IconButton(icon=ft.Icons.LOCAL_SHIPPING_ROUNDED, icon_color="white", bgcolor=deliv_bg, icon_size=16, width=32, height=32, padding=0, tooltip="Confirm Delivery (Next day onwards)", on_click=lambda e, d=target_date: self.confirm_day_delivery(d)),
                            ft.IconButton(icon=ft.Icons.PRINT, icon_color="white", bgcolor=self.theme["PRIMARY"], icon_size=16, width=32, height=32, padding=0, tooltip="Print All Memos", on_click=lambda e, d=target_date: self.print_all_memos_for_date(d)),
                        ],
                    ),
                ],
            ),
        )
        self.frozen_top.controls.extend([hdr_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        if not shops:
            self.body_area.controls.append(self._empty_state_card(ft.Icons.RECEIPT_LONG_ROUNDED, f"No Orders on {target_date}", "Tap the Order tab below to take a new shop order."))
            self.page.update()
            return

        shop_lbl_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        for shop_name, total, item_cnt, disc in shops:
            net_val = max(0.0, (total or 0.0) - (disc or 0.0))
            disc_note = f" (Disc: ৳{disc:,.0f})" if disc and disc > 0 else ""
            self.body_area.controls.append(
                ft.Container(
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
                            ft.Column(spacing=1, expand=True, controls=[ft.Text(shop_name, size=14, weight=ft.FontWeight.BOLD, color=shop_lbl_fg), ft.Text(f"{item_cnt} items ordered{disc_note}", size=11, color=self.theme["TEXT_MUTED"])]),
                            ft.Text(f"৳ {net_val:,.0f}", size=14, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                        ],
                    ),
                )
            )
        self.page.update()
    def _open_add_item_to_memo_dialog(self, shop_name, shop_phone, shop_addr, target_date, cur_disc):
        if not self.cached_products:
            self.show_info_dialog("No Products", "Add products from Manage Products first!")
            return

        self.cursor.execute("SELECT product_name, quantity FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)", (shop_name, target_date.strip()))
        existing_map = {r[0]: (r[1] or 0) for r in self.cursor.fetchall()}
        qty_inputs = dict(existing_map)
        search_q = [""]
        list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, height=230)

        def rebuild_list():
            q = search_q[0].strip().lower()
            list_col.controls.clear()
            for _, pname, pprice, pcat, _ in self.cached_products:
                if q in pname.lower() or q in pcat.lower():
                    cur_v = qty_inputs.get(pname, 0)
                    q_tf = ft.TextField(value=str(cur_v) if cur_v > 0 else "", hint_text="0", width=52, height=32, text_size=13, text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER, content_padding=ft.padding.symmetric(horizontal=4, vertical=2), bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["ACCENT"] if cur_v > 0 else self.theme["BORDER_COLOR"])

                    def make_qty_handler(pr_name, tf_ctrl):
                        def on_q_change(ev):
                            raw = tf_ctrl.value.strip()
                            try:
                                val = max(0, int(raw)) if raw else 0
                            except ValueError:
                                val = 0
                            qty_inputs[pr_name] = val
                            tf_ctrl.border_color = self.theme["ACCENT"] if val > 0 else self.theme["BORDER_COLOR"]
                            tf_ctrl.update()
                        return on_q_change

                    q_tf.on_change = make_qty_handler(pname, q_tf)
                    list_col.controls.append(ft.Container(padding=ft.padding.symmetric(horizontal=8, vertical=6), bgcolor=self.theme["BG_COLOR"], border_radius=6, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=1, expand=True, controls=[ft.Text(pname, size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"{pcat} | ৳{pprice:,.0f}", size=10, color=self.theme["TEXT_MUTED"])]), q_tf])))
            self.page.update()
        def on_s_change(ev):
            search_q[0] = ev.control.value
            rebuild_list()

        def on_done_click(ev):
            if qty_inputs == existing_map:
                dlg.open = False
                self.page.update()
                return
            price_map = {r[1]: r[2] for r in self.cached_products}
            for pname, new_q in qty_inputs.items():
                old_q = existing_map.get(pname, 0)
                if new_q == old_q:
                    continue
                if new_q <= 0:
                    self.cursor.execute("DELETE FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?) AND product_name=?", (shop_name, target_date.strip(), pname))
                elif old_q > 0:
                    pprice = price_map.get(pname, 0.0)
                    self.cursor.execute("UPDATE orders SET quantity=?, total_price=? WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?) AND product_name=?", (new_q, new_q * pprice, shop_name, target_date.strip(), pname))
                else:
                    pprice = price_map.get(pname, 0.0)
                    self.cursor.execute("INSERT INTO orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (shop_name, shop_phone, shop_addr, pname, new_q, new_q * pprice, target_date.strip(), cur_disc))
            self.conn.commit()
            dlg.open = False
            self.show_shop_order_details(shop_name, target_date)
            self.show_snack("Memo items updated!")

        rebuild_list()
        done_btn = ft.TextButton(content=ft.Text("Done", color=self.theme["ACCENT"], size=14, weight=ft.FontWeight.BOLD), on_click=on_done_click)
        dlg = ft.AlertDialog(title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4), content_padding=ft.padding.symmetric(horizontal=16, vertical=8), actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8), title=ft.Text("Add Item to Memo", size=15, weight=ft.FontWeight.BOLD), content=ft.Column(tight=True, width=285, spacing=6, controls=[ft.TextField(hint_text="Search Products...", text_size=13, on_change=on_s_change), list_col]), actions=[done_btn])
        self._open_overlay(dlg)
    def show_shop_order_details(self, shop_name, order_date=None):
        self.clear_body()
        target_date = (order_date or self.orders_filter_date).strip()
        self.cursor.execute("SELECT id, product_name, quantity, total_price, shop_phone, shop_address, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)", (shop_name, target_date))
        items = self.cursor.fetchall()
        if not items:
            self.show_orders_list_screen(target_date)
            return

        shop_phone, shop_addr = items[0][4] or "N/A", items[0][5] or "N/A"
        sub_bill, disc_bill = sum(row[3] for row in items), max(row[6] for row in items)
        net_bill = max(0.0, sub_bill - disc_bill)
        memo_total_txt = ft.Text(f"Net: ৳ {net_bill:,.0f}", size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])
        disc_sub_txt = ft.Text(f"Sub: ৳{sub_bill:,.0f} • Disc: ৳{disc_bill:,.0f}" if disc_bill > 0 else f"Phone: {shop_phone}", size=10.5, weight=ft.FontWeight.W_500, color=self.theme["TEXT_DARK"])

        def send_memo_to_due(ev=None):
            self.cursor.execute("SELECT SUM(total_price), MAX(COALESCE(discount, 0)) FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)", (shop_name, target_date))
            r = self.cursor.fetchone()
            cur_n = max(0.0, (r[0] or 0.0) - (r[1] or 0.0)) if r else net_bill
            self.open_due_entry_dialog(default_type="DUE", preset_shop=shop_name, preset_phone="" if shop_phone == "N/A" else shop_phone, preset_amount=f"{cur_n:g}", preset_note=f"Order Memo ({target_date})")
        def print_single_memo(e=None):
            self.cursor.execute("SELECT product_name, quantity, total_price, COALESCE(discount, 0) FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)", (shop_name, target_date))
            cur_items = self.cursor.fetchall()
            cur_sub = sum(r[2] for r in cur_items)
            cur_disc = max(r[3] for r in cur_items) if cur_items else 0.0
            lines = ["================================", "EasyOrder", f"ORDER MEMO - {target_date}", f"Shop: {shop_name}", f"Phone: {shop_phone}", f"Address: {shop_addr}", "--------------------------------"]
            for pname, qty, tprice, _ in cur_items:
                lines.append(f"{pname} x{qty} = Tk.{tprice:,.0f}")
            lines.append("--------------------------------")
            if cur_disc > 0:
                lines.extend([f"Sub Total: Tk.{cur_sub:,.0f}", f"Discount: -Tk.{cur_disc:,.0f}"])
            lines.extend([f"NET PAYABLE: Tk.{max(0.0, cur_sub - cur_disc):,.0f}", "================================\n\n\n"])
            self.send_to_bluetooth_printer("\n".join(lines), title="Memo Receipt")

        due_tint_bg = "#451A03" if self.is_dark_mode else "#FEF3C7"
        due_tint_fg = "#FBBF24" if self.is_dark_mode else "#B45309"
        top_bar = ft.Container(padding=ft.padding.symmetric(horizontal=16, vertical=4), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[self._back_btn(lambda e: self.show_orders_list_screen(target_date)), ft.Row(spacing=7, controls=[ft.Container(height=32, bgcolor=self.theme["ACCENT"], border_radius=8, padding=ft.padding.symmetric(horizontal=10), alignment=ft.alignment.center, on_click=lambda e: self._open_add_item_to_memo_dialog(shop_name, shop_phone, shop_addr, target_date, disc_bill), content=ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, color="white", size=14), ft.Text("Add Item", color="white", size=11, weight=ft.FontWeight.BOLD)])), ft.Container(height=32, bgcolor=due_tint_bg, border=ft.border.all(1.2, self.theme["WARNING"]), border_radius=8, padding=ft.padding.symmetric(horizontal=10), alignment=ft.alignment.center, on_click=send_memo_to_due, content=ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, color=due_tint_fg, size=14), ft.Text("Send to Due", color=due_tint_fg, size=11, weight=ft.FontWeight.BOLD)]))])]))
        shop_hdr_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        call_bg = "#064E3B" if self.is_dark_mode else "#D1FAE5"
        print_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        print_fg = "#93C5FD" if self.is_dark_mode else self.theme["PRIMARY"]
        bill_strip_bg = "#0F172A" if self.is_dark_mode else self.theme["STRIP_BG"]

        info_card = ft.Container(margin=ft.margin.symmetric(horizontal=16, vertical=2), bgcolor=self.theme["CARD_BG"], border=ft.border.only(left=ft.BorderSide(4, self.theme["SECONDARY"]), top=ft.BorderSide(1, self.theme["BORDER_COLOR"]), right=ft.BorderSide(4, self.theme["SECONDARY"]), bottom=ft.BorderSide(1, self.theme["BORDER_COLOR"])), border_radius=8, padding=ft.padding.symmetric(horizontal=10, vertical=6), content=ft.Column(spacing=5, controls=[ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[self._shop_avatar(shop_name, size=28), ft.Column(spacing=1, expand=True, controls=[ft.Text(shop_name, size=13, weight=ft.FontWeight.BOLD, color=shop_hdr_fg, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS), ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, size=11, color=self.theme["TEXT_MUTED"]), ft.Text(shop_addr, size=10.5, color=self.theme["TEXT_MUTED"], expand=True)]), ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, size=10.5, color=self.theme["TEXT_MUTED"]), ft.Text(target_date, size=10.5, color=self.theme["TEXT_MUTED"])])]), ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.CALL, icon_color=self.theme["ACCENT"], bgcolor=call_bg, icon_size=14, width=27, height=27, padding=0, tooltip="Call Shop", on_click=lambda e: self._call_shop(shop_phone)), ft.IconButton(icon=ft.Icons.PRINT, icon_color=print_fg, bgcolor=print_bg, icon_size=14, width=27, height=27, padding=0, tooltip="Print / Share Memo", on_click=print_single_memo), ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="white", bgcolor=self.theme["DANGER"], icon_size=14, width=27, height=27, padding=0, tooltip="Delete Memo", on_click=lambda e, s=shop_name, d=target_date: self.delete_shop_memo(s, d))])]), ft.Container(bgcolor=bill_strip_bg, border_radius=5, padding=ft.padding.symmetric(horizontal=8, vertical=4), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[disc_sub_txt, memo_total_txt]))]))
        self.frozen_top.controls.extend([top_bar, info_card, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        for oid, pname, qty, tprice, _, _, _ in items:
            unit_price = (tprice / qty) if qty > 0 else 0
            qty_txt = ft.Text(str(qty), size=14, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], width=28, text_align=ft.TextAlign.CENTER)
            price_txt = ft.Row(
                spacing=4,
                controls=[
                    ft.Text(f"৳{unit_price:,.0f} × {qty} =", size=11, color=self.theme["TEXT_MUTED"]),
                    ft.Text(f"৳{tprice:,.0f}", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                ],
            )
            row = ft.Container(margin=ft.margin.symmetric(horizontal=16, vertical=3), padding=ft.padding.symmetric(horizontal=12, vertical=9), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=8)

            def make_memo_row_handlers(item_id, u_price, q_ctrl, p_ctrl, r_ctrl):
                sel_state = {"marked": False}
                def toggle_mark(e):
                    sel_state["marked"] = not sel_state["marked"]
                    m = sel_state["marked"]
                    r_ctrl.bgcolor = self.theme["HIGHLIGHT_BG"] if m else self.theme["CARD_BG"]
                    r_ctrl.border = ft.border.all(1.8 if m else 1, self.theme["ACCENT"] if m else self.theme["BORDER_COLOR"])
                    r_ctrl.update()
                return toggle_mark, lambda e: self.adjust_saved_item_qty(item_id, -1, u_price, q_ctrl, p_ctrl, r_ctrl, shop_name, target_date, memo_total_txt, disc_sub_txt), lambda e: self.adjust_saved_item_qty(item_id, 1, u_price, q_ctrl, p_ctrl, r_ctrl, shop_name, target_date, memo_total_txt, disc_sub_txt)

            t_fn, m_fn, p_fn = make_memo_row_handlers(oid, unit_price, qty_txt, price_txt, row)
            row.on_click = t_fn
            row.content = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=2, expand=True, controls=[ft.Text(pname, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), price_txt]), ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.REMOVE, icon_size=16, width=32, height=32, bgcolor=self.theme["BTN_NEUTRAL"], on_click=m_fn), qty_txt, ft.IconButton(icon=ft.Icons.ADD, icon_size=16, width=32, height=32, bgcolor=self.theme["BTN_NEUTRAL"], on_click=p_fn)])])
            self.body_area.controls.append(row)
        self.page.update()
    def adjust_saved_item_qty(self, oid, delta, unit_price, qty_txt, price_txt, row_ctrl, shop_name, target_date, memo_total_txt, disc_sub_txt):
        self.cursor.execute("SELECT quantity FROM orders WHERE id=?", (oid,))
        res = self.cursor.fetchone()
        if not res:
            return
        new_qty = res[0] + delta

        def refresh_grand():
            self.cursor.execute("SELECT SUM(total_price), MAX(COALESCE(discount, 0)) FROM orders WHERE shop_name=? AND DATE(TRIM(order_date))=DATE(?)", (shop_name, target_date.strip()))
            g_row = self.cursor.fetchone()
            if not g_row or g_row[0] is None:
                self.show_orders_list_screen(target_date)
            else:
                new_sub = g_row[0]
                cur_disc = min(new_sub, g_row[1] or 0.0)
                memo_total_txt.value = f"Net: ৳ {max(0.0, new_sub - cur_disc):,.0f}"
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
        self.cursor.execute("UPDATE orders SET quantity=?, total_price=? WHERE id=?", (new_qty, new_total, oid))
        self.conn.commit()
        qty_txt.value = str(new_qty)
        price_txt.controls[0].value = f"৳{unit_price:,.0f} × {new_qty} ="
        price_txt.controls[1].value = f"৳{new_total:,.0f}"
        refresh_grand()
    def show_summary_screen(self, selected_date=None):
        if isinstance(selected_date, str):
            self.summary_filter_date = selected_date.strip()

        self.clear_body()
        self.update_nav_bar("Godown")
        target_date = self.summary_filter_date.strip()

        self.cursor.execute("SELECT product_name, SUM(quantity), SUM(total_price) FROM orders WHERE DATE(TRIM(order_date))=DATE(?) GROUP BY product_name ORDER BY product_name", (target_date,))
        rows = self.cursor.fetchall()
        self.cursor.execute("SELECT SUM(d) FROM (SELECT MAX(COALESCE(discount, 0)) as d FROM orders WHERE DATE(TRIM(order_date))=DATE(?) GROUP BY shop_name)", (target_date,))
        total_disc = self.cursor.fetchone()[0] or 0.0

        def build_summary_print_text():
            if not rows:
                return ""
            tot_p = sum((r[1] or 0) for r in rows)
            g_sub = sum((r[2] or 0.0) for r in rows)
            lines = ["================================", "EasyOrder", f"GODOWN SUMMARY - {target_date}", "--------------------------------"]
            for pname, qty, tprice in rows:
                lines.append(f"{pname}: {qty or 0} pcs = Tk.{tprice or 0:,.0f}")
            lines.extend(["--------------------------------", f"Total Items: {tot_p} pcs ({len(rows)} types)"])
            if total_disc > 0:
                lines.append(f"Total Discount: -Tk.{total_disc:,.0f}")
            lines.extend([f"NET GRAND TOTAL: Tk.{max(0.0, g_sub - total_disc):,.0f}", "================================\n\n\n"])
            return "\n".join(lines)

        def print_summary(e=None):
            if not rows:
                self.show_snack("No summary data to print!", is_error=True)
                return
            self.send_to_bluetooth_printer(build_summary_print_text(), title="Print Summary")
        hdr_bar = ft.Container(
            bgcolor=self.theme["CARD_BG"],
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(spacing=1, expand=True, controls=[ft.Text("Godown Summary", size=15, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"Date: {target_date}", size=11, color=self.theme["TEXT_MUTED"])]),
                    ft.Row(
                        spacing=5,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.IconButton(icon=ft.Icons.CALENDAR_TODAY, icon_color="white", bgcolor=self.theme["SECONDARY"], icon_size=16, width=32, height=32, padding=0, tooltip=f"Select Date ({target_date})", on_click=lambda e, d=target_date: self.open_date_picker(d, lambda nd: self.show_summary_screen(nd))),
                            ft.IconButton(icon=ft.Icons.PRINT, icon_color="white", bgcolor=self.theme["PRIMARY"], icon_size=16, width=32, height=32, padding=0, tooltip="Print Summary", on_click=print_summary),
                        ],
                    ),
                ],
            ),
        )

        self.frozen_top.controls.extend([hdr_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        if not rows:
            self.body_area.controls.append(self._empty_state_card(ft.Icons.INVENTORY_ROUNDED, f"No Godown Data for {target_date}", "Product summary will appear automatically once orders are placed."))
            self.page.update()
            return

        total_pcs = sum((r[1] or 0) for r in rows)
        sub_total = sum((r[2] or 0.0) for r in rows)
        grand_total = max(0.0, sub_total - total_disc)
        strip_fg = "white" if self.is_dark_mode else self.theme["PRIMARY"]
        tot_bar = ft.Container(bgcolor=self.theme["STRIP_BG"], padding=ft.padding.symmetric(horizontal=16, vertical=10), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"Total Ordered: {total_pcs} pcs ({len(rows)} items)", size=12, weight=ft.FontWeight.BOLD, color=strip_fg, expand=True), ft.Text(f"৳ {grand_total:,.0f}", size=13, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])]))
        self.frozen_top.controls.extend([tot_bar, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])

        qty_pill_bg = "#1E3A8A" if self.is_dark_mode else "#EFF6FF"
        qty_pill_fg = "#93C5FD" if self.is_dark_mode else "#1D4ED8"
        for pname, qty, tprice in rows:
            qty_badge = ft.Container(
                bgcolor=qty_pill_bg,
                border_radius=6,
                padding=ft.padding.symmetric(horizontal=8, vertical=2),
                content=ft.Text(f"{qty or 0} pcs", size=11.5, weight=ft.FontWeight.BOLD, color=qty_pill_fg),
            )
            card = ft.Container(
                margin=ft.margin.symmetric(horizontal=16, vertical=3),
                padding=ft.padding.symmetric(horizontal=14, vertical=10),
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.all(1, self.theme["BORDER_COLOR"]),
                border_radius=8,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    controls=[
                        ft.Text(pname, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True),
                        qty_badge,
                        ft.Text(f"৳{tprice or 0.0:,.0f}", size=13, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"]),
                    ],
                ),
            )
            def make_godown_toggle(c_ctrl):
                state = {"marked": False}
                def toggle_card(e):
                    state["marked"] = not state["marked"]
                    m = state["marked"]
                    c_ctrl.bgcolor = self.theme["HIGHLIGHT_BG"] if m else self.theme["CARD_BG"]
                    c_ctrl.border = ft.border.all(1.8 if m else 1, self.theme["ACCENT"] if m else self.theme["BORDER_COLOR"])
                    c_ctrl.update()
                return toggle_card
            card.on_click = make_godown_toggle(card)
            self.body_area.controls.append(card)
        self.page.update()
