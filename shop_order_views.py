import flet as ft
import sqlite3
from datetime import datetime


class ShopOrderMixin:
    def open_edit_shop_dialog(self, sid, cur_name, cur_phone, cur_addr, cur_area=""):
        e_name = ft.TextField(label="SHOP NAME", value=cur_name, text_size=14)
        e_phone = ft.TextField(label="Phone Number", value=cur_phone or "", text_size=14)
        e_area = ft.TextField(label="Area / Market (e.g. Bazar)", value=cur_area or "", text_size=14)
        e_addr = ft.TextField(label="Shop Address", value=cur_addr or "", text_size=14)

        def save_changes(ev):
            n_name, n_phone, n_area, n_addr = e_name.value.strip(), e_phone.value.strip(), e_area.value.strip(), e_addr.value.strip()
            if not n_name:
                self.show_snack("Please enter SHOP NAME!", is_error=True)
                return
            try:
                self.cursor.execute("UPDATE shops SET name=?, phone=?, address=?, area=? WHERE id=?", (n_name, n_phone, n_addr, n_area, sid))
                self.conn.commit()
                self.refresh_memory_cache()
                dlg.open = False
                self.show_manage_shops_screen()
                self.show_snack("Shop updated successfully!")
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
            content=ft.Column(tight=True, spacing=10, controls=[e_name, e_phone, e_area, e_addr]),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Update", bgcolor=self.theme["ACCENT"], color="white", on_click=save_changes)],
        )
        self._open_overlay(dlg)

    def show_manage_shops_screen(self, e=None):
        self.clear_body()
        field_fill = "#0F172A" if self.is_dark_mode else "#F8FAFC"
        top_nav = ft.Container(
            padding=ft.padding.only(left=15, right=15, top=8, bottom=4),
            content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[self._back_btn(self.show_home_screen), ft.Text("Manage Shops", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"])]),
        )
        s_name = ft.TextField(hint_text="SHOP NAME", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=35, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))
        s_phone = ft.TextField(hint_text="Phone", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=35, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))
        s_area = ft.TextField(hint_text="Area / Route", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=35, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))
        s_addr = ft.TextField(hint_text="Shop Address", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=35, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))

        def save_shop(ev):
            name, phone, area, addr = s_name.value.strip(), s_phone.value.strip(), s_area.value.strip(), s_addr.value.strip()
            if not name:
                self.show_snack("Please enter SHOP NAME!", is_error=True)
                return
            try:
                self.cursor.execute("INSERT INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)", (name, phone, addr, area))
                self.conn.commit()
                self.refresh_memory_cache()
                self.show_manage_shops_screen()
                self.show_snack("Shop saved successfully!")
            except sqlite3.IntegrityError:
                self.show_snack("This shop name already exists!", is_error=True)

        save_shop_btn = ft.Container(
            height=36,
            bgcolor=self.theme["ACCENT"],
            border_radius=8,
            alignment=ft.alignment.center,
            on_click=save_shop,
            content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=5, controls=[ft.Icon(ft.Icons.ADD_BUSINESS_ROUNDED, color="white", size=16), ft.Text("Save Shop", color="white", size=13, weight=ft.FontWeight.BOLD)]),
        )

        form_card = ft.Container(
            margin=ft.margin.symmetric(horizontal=15, vertical=3),
            padding=9,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=10,
            content=ft.Column(spacing=6, controls=[s_name, ft.Row(spacing=6, controls=[s_phone, s_area]), s_addr, save_shop_btn]),
        )
        all_saved_shops = self.cached_shops
        areas = sorted(list({(r[4] or "").strip() for r in all_saved_shops if (r[4] or "").strip()}))
        if self.selected_area_filter != "All" and self.selected_area_filter not in areas:
            self.selected_area_filter = "All"

        shop_search_q = [""]
        shop_count_txt = ft.Text("0 Shops", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"])
        area_chips_row = ft.Row(spacing=6, scroll=ft.ScrollMode.AUTO)
        if areas:
            for ar in ["All"] + areas:
                is_sel = ar == self.selected_area_filter
                area_chips_row.controls.append(ft.Container(padding=ft.padding.symmetric(horizontal=10, vertical=4), border_radius=14, bgcolor=self.theme["SECONDARY"] if is_sel else self.theme["BTN_NEUTRAL"], on_click=lambda e, a=ar: self._filter_shops_by_area(a), content=ft.Text(ar, size=11, weight=ft.FontWeight.BOLD, color="white" if is_sel else self.theme["TEXT_DARK"])))

        edit_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        edit_fg = "#93C5FD" if self.is_dark_mode else self.theme["PRIMARY"]
        del_bg = "#450A0A" if self.is_dark_mode else "#FEE2E2"
        area_bg = "#0C4A6E" if self.is_dark_mode else "#E0F2FE"
        area_fg = "#38BDF8" if self.is_dark_mode else "#0369A1"

        def render_shops_list(update_ui=False):
            q = shop_search_q[0].strip().lower()
            filtered_shops = [
                s for s in all_saved_shops
                if (self.selected_area_filter == "All" or (s[4] or "").strip() == self.selected_area_filter)
                and (not q or q in s[1].lower() or q in (s[2] or "").lower() or q in (s[3] or "").lower() or q in (s[4] or "").lower())
            ]
            shop_count_txt.value = f"{len(filtered_shops)} Shops"
            self.body_area.controls.clear()
            if not filtered_shops:
                self.body_area.controls.append(self._empty_state_card(ft.Icons.STOREFRONT_ROUNDED, "No Matching Shops" if q else "No Saved Shops Yet", "Try a different keyword or add a new shop above." if q else "Add shop name, phone and area above to build your route list."))
            else:
                for sid, name, phone, addr, area in filtered_shops:
                    area_pill = ft.Container(padding=ft.padding.symmetric(horizontal=6, vertical=1), border_radius=6, bgcolor=area_bg, content=ft.Text(area.strip(), size=9.5, weight=ft.FontWeight.BOLD, color=area_fg)) if area and area.strip() else ft.Container()
                    self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=ft.padding.symmetric(horizontal=10, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=10, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[self._shop_avatar(name, size=34), ft.Column(spacing=2, expand=True, controls=[ft.Row(spacing=5, controls=[ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), area_pill]), ft.Text(f"{phone or 'No phone'} • {addr or 'No address'}", size=10.5, color=self.theme["TEXT_MUTED"])]), ft.Row(spacing=5, controls=[ft.Container(width=30, height=30, border_radius=8, bgcolor=edit_bg, alignment=ft.alignment.center, tooltip="Edit Shop", on_click=lambda e, i=sid, n=name, p=phone, a=addr, ar=area or "": self.open_edit_shop_dialog(i, n, p, a, ar), content=ft.Icon(ft.Icons.EDIT_ROUNDED, color=edit_fg, size=15)), ft.Container(width=30, height=30, border_radius=8, bgcolor=del_bg, alignment=ft.alignment.center, tooltip="Delete Shop", on_click=lambda e, i=sid: self.delete_shop(i), content=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, color=self.theme["DANGER"], size=16))])])))
            if update_ui:
                self.page.update()

        def on_shop_search_change(ev):
            shop_search_q[0] = ev.control.value
            render_shops_list(update_ui=True)

        shop_search_tf = ft.TextField(hint_text="Search shop, phone or area...", prefix_icon=ft.Icons.SEARCH, bgcolor=self.theme["CARD_BG"], border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=11.5, height=31, content_padding=ft.padding.symmetric(horizontal=8, vertical=0), on_change=on_shop_search_change)
        list_hdr = ft.Container(padding=ft.padding.symmetric(horizontal=15, vertical=3), content=ft.Column(spacing=4, controls=[ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Saved Shops List", size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), shop_count_txt]), shop_search_tf, area_chips_row if areas else ft.Container()]))
        self.frozen_top.controls.extend([top_nav, form_card, list_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        render_shops_list(update_ui=False)
        self.page.update()
    def _filter_shops_by_area(self, area_name):
        self.selected_area_filter = area_name
        self.show_manage_shops_screen()

    def delete_shop(self, sid):
        def do_del():
            self.cursor.execute("DELETE FROM shops WHERE id=?", (sid,))
            self.conn.commit()
            self.refresh_memory_cache()
            self.show_manage_shops_screen()
        self.show_confirm_dialog("Confirm Delete", "Delete this saved shop?", do_del)

    def open_edit_product_dialog(self, pid, cur_name, cur_price, cur_cat, cur_cost=0.0):
        e_name = ft.TextField(label="Product Name", value=cur_name, text_size=14)
        e_price = ft.TextField(label="Selling Price (৳)", value=str(cur_price), keyboard_type=ft.KeyboardType.NUMBER, text_size=14)
        e_cost = ft.TextField(label="Cost Price (৳) - Optional", value=f"{cur_cost:g}" if cur_cost > 0 else "", keyboard_type=ft.KeyboardType.NUMBER, text_size=14)
        e_cat = ft.TextField(label="Category Name", value=cur_cat, text_size=14)

        def save_changes(ev):
            n_name, n_price, n_cost, n_cat = e_name.value.strip(), e_price.value.strip(), e_cost.value.strip(), e_cat.value.strip()
            if not n_name or not n_price or not n_cat:
                self.show_snack("Please fill required fields!", is_error=True)
                return
            try:
                val = float(n_price)
                c_val = float(n_cost) if n_cost else 0.0
            except ValueError:
                self.show_snack("Price must be a valid number!", is_error=True)
                return
            self.cursor.execute("UPDATE products SET name=?, price=?, category=?, cost_price=? WHERE id=?", (n_name, val, n_cat, c_val, pid))
            self.conn.commit()
            self.refresh_memory_cache()
            dlg.open = False
            self.show_manage_products_screen()
            self.show_snack("Product updated successfully!")

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text("Edit Product", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, spacing=10, controls=[e_name, e_price, e_cost, e_cat]),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Update", bgcolor=self.theme["ACCENT"], color="white", on_click=save_changes)],
        )
        self._open_overlay(dlg)
    def show_manage_products_screen(self, e=None):
        self.clear_body()
        field_fill = "#0F172A" if self.is_dark_mode else "#F8FAFC"
        top_nav = ft.Container(padding=ft.padding.only(left=15, right=15, top=8, bottom=4), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[self._back_btn(self.show_home_screen), ft.Text("Manage Products", size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"])]))
        p_name = ft.TextField(hint_text="Product Name", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=35, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))
        p_price = ft.TextField(hint_text="Sell Price (৳)", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, keyboard_type=ft.KeyboardType.NUMBER, text_size=12.5, height=35, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))
        p_cost = ft.TextField(hint_text="Cost Price (৳)", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, keyboard_type=ft.KeyboardType.NUMBER, text_size=12.5, height=35, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))
        p_cat = ft.TextField(hint_text="Category Name", bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=35, content_padding=ft.padding.symmetric(horizontal=10, vertical=2))

        def save_prod(ev):
            name, price, cost_s, cat = p_name.value.strip(), p_price.value.strip(), p_cost.value.strip(), p_cat.value.strip()
            if not name or not price or not cat:
                self.show_snack("Please fill required fields!", is_error=True)
                return
            try:
                val = float(price)
                c_val = float(cost_s) if cost_s else 0.0
            except ValueError:
                self.show_snack("Price must be a valid number!", is_error=True)
                return
            self.cursor.execute("INSERT INTO products (name, price, category, cost_price) VALUES (?, ?, ?, ?)", (name, val, cat, c_val))
            self.conn.commit()
            self.refresh_memory_cache()
            self.show_manage_products_screen()
            self.show_snack("Product added!")

        save_prod_btn = ft.Container(height=36, bgcolor=self.theme["ACCENT"], border_radius=8, alignment=ft.alignment.center, on_click=save_prod, content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=5, controls=[ft.Icon(ft.Icons.ADD_BOX_ROUNDED, color="white", size=16), ft.Text("Save Product", color="white", size=13, weight=ft.FontWeight.BOLD)]))
        form_card = ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=9, bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=10, content=ft.Column(spacing=6, controls=[p_name, ft.Row(spacing=6, controls=[p_price, p_cost]), p_cat, save_prod_btn]))
        all_prods = self.cached_products
        prod_search_q = [""]
        prod_count_txt = ft.Text("0 Items", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["SECONDARY"])
        edit_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        edit_fg = "#93C5FD" if self.is_dark_mode else self.theme["PRIMARY"]
        del_bg = "#450A0A" if self.is_dark_mode else "#FEE2E2"

        def render_prods_list(update_ui=False):
            q = prod_search_q[0].strip().lower()
            filtered_prods = [p for p in all_prods if not q or q in p[1].lower() or q in p[3].lower()]
            prod_count_txt.value = f"{len(filtered_prods)} Items"
            self.body_area.controls.clear()
            if not filtered_prods:
                self.body_area.controls.append(self._empty_state_card(ft.Icons.INVENTORY_2_ROUNDED, "No Matching Products" if q else "No Products Found", "Try a different keyword or add a product above." if q else "Add your products with price and category above."))
            else:
                for pid, name, price, cat, cost_p in filtered_prods:
                    c_icon, c_fg, c_bg_l, c_bg_d = self._get_category_style(cat)
                    icon_box = ft.Container(width=34, height=34, border_radius=9, bgcolor=c_bg_d if self.is_dark_mode else c_bg_l, alignment=ft.alignment.center, content=ft.Icon(c_icon, size=17, color=c_fg))
                    cost_tag = f" • Cost: ৳{cost_p:,.0f}" if cost_p and cost_p > 0 else ""
                    cat_pill = ft.Container(padding=ft.padding.symmetric(horizontal=6, vertical=1), border_radius=5, bgcolor=c_bg_d if self.is_dark_mode else c_bg_l, content=ft.Text(cat, size=9.5, weight=ft.FontWeight.BOLD, color=c_fg))
                    self.body_area.controls.append(ft.Container(margin=ft.margin.symmetric(horizontal=15, vertical=3), padding=ft.padding.symmetric(horizontal=10, vertical=8), bgcolor=self.theme["CARD_BG"], border=ft.border.all(1, self.theme["BORDER_COLOR"]), border_radius=10, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=8, controls=[icon_box, ft.Column(spacing=2, expand=True, controls=[ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS), ft.Row(spacing=5, controls=[cat_pill, ft.Text(f"৳{price:,.0f}{cost_tag}", size=10.5, color=self.theme["TEXT_MUTED"])])]), ft.Row(spacing=5, controls=[ft.Container(width=30, height=30, border_radius=8, bgcolor=edit_bg, alignment=ft.alignment.center, tooltip="Edit Product", on_click=lambda e, i=pid, n=name, p=price, c=cat, cp=cost_p: self.open_edit_product_dialog(i, n, p, c, cp), content=ft.Icon(ft.Icons.EDIT_ROUNDED, color=edit_fg, size=15)), ft.Container(width=30, height=30, border_radius=8, bgcolor=del_bg, alignment=ft.alignment.center, tooltip="Delete Product", on_click=lambda e, i=pid: self.delete_product(i), content=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, color=self.theme["DANGER"], size=16))])])))
            if update_ui:
                self.page.update()

        def on_prod_search_change(ev):
            prod_search_q[0] = ev.control.value
            render_prods_list(update_ui=True)

        prod_search_tf = ft.TextField(hint_text="Search product or category...", prefix_icon=ft.Icons.SEARCH, bgcolor=self.theme["CARD_BG"], border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=11.5, height=31, content_padding=ft.padding.symmetric(horizontal=8, vertical=0), on_change=on_prod_search_change)
        list_hdr = ft.Container(padding=ft.padding.symmetric(horizontal=15, vertical=4), content=ft.Column(spacing=4, controls=[ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Existing Products", size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), prod_count_txt]), prod_search_tf]))
        self.frozen_top.controls.extend([top_nav, form_card, list_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        render_prods_list(update_ui=False)
        self.page.update()
    def delete_product(self, pid):
        def do_del():
            self.cursor.execute("DELETE FROM products WHERE id=?", (pid,))
            self.conn.commit()
            self.refresh_memory_cache()
            self.show_manage_products_screen()
        self.show_confirm_dialog("Confirm Delete", "Delete this product?", do_del)

    def _open_shop_selector_dialog(self, e=None):
        all_shops = [(r[1], r[2], r[3], r[4]) for r in self.cached_shops]
        if not all_shops:
            self.show_info_dialog("No Saved Shops", "Add shops from Home -> Manage Shops first!")
            return
        areas = sorted(list({(r[3] or "").strip() for r in all_shops if (r[3] or "").strip()}))
        active_area, search_val = ["All"], [""]
        list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, height=230)
        area_row = ft.Row(spacing=5, scroll=ft.ScrollMode.AUTO)

        def rebuild_area_chips():
            area_row.controls.clear()
            if not areas:
                return
            for ar in ["All"] + areas:
                sel = ar == active_area[0]
                area_row.controls.append(ft.Container(padding=ft.padding.symmetric(horizontal=9, vertical=4), border_radius=12, bgcolor=self.theme["SECONDARY"] if sel else self.theme["BTN_NEUTRAL"], on_click=lambda ev, a=ar: pick_area(a), content=ft.Text(ar, size=11, weight=ft.FontWeight.BOLD, color="white" if sel else self.theme["TEXT_DARK"])))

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
                    list_col.controls.append(ft.Container(padding=8, bgcolor=self.theme["BG_COLOR"], border_radius=6, on_click=lambda ev, n=sname, p=sphone or "", a=saddr or "": select_shop(n, p, a), content=ft.Row(spacing=8, controls=[self._shop_avatar(sname, size=28), ft.Text(f"{sname} {tag}({saddr or 'No Address'})", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], expand=True)])))
            self.page.update()

        def select_shop(n, p, a):
            dlg.open = False
            self.shop_name, self.shop_phone, self.shop_address = n, p, a
            self.show_order_screen()

        def on_search_change(ev):
            search_val[0] = ev.control.value
            refresh_shops()

        def close_dlg(ev):
            dlg.open = False
            self.page.update()

        rebuild_area_chips()
        refresh_shops()
        dlg = ft.AlertDialog(title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4), content_padding=ft.padding.symmetric(horizontal=16, vertical=8), actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8), title=ft.Text("Select Saved Shop", weight=ft.FontWeight.BOLD), content=ft.Column(tight=True, width=285, spacing=6, controls=[ft.TextField(hint_text="Search shop, phone or area...", text_size=13, on_change=on_search_change), area_row, list_col]), actions=[ft.TextButton("Close", on_click=close_dlg)])
        self._open_overlay(dlg)
    def _get_category_style(self, cat_name):
        c = (cat_name or "").strip().lower()
        if any(k in c for k in ("৫ টাকা", "5 টাকা", "5 taka", "১০ টাকা", "10 টাকা", "10 taka", "টাকা", "taka")):
            return ft.Icons.PAYMENTS_ROUNDED, "#059669", "#D1FAE5", "#064E3B"
        if any(k in c for k in ("বিস্কুট", "biscuit")):
            return ft.Icons.COOKIE_ROUNDED, "#D97706", "#FEF3C7", "#451A03"
        if any(k in c for k in ("বইয়াম", "বয়াম", "jar")):
            return ft.Icons.INVENTORY_2_ROUNDED, "#7C3AED", "#EDE9FE", "#2E1065"
        if any(k in c for k in ("নুডলস", "নুডুলস", "পাস্তা", "সেমাই", "noodle", "pasta", "semai")):
            return ft.Icons.RAMEN_DINING_ROUNDED, "#EA580C", "#FFEDD5", "#431407"
        if any(k in c for k in ("tang", "ট্যাং", "লিচু", "lichu", "জুস", "juice")):
            return ft.Icons.LOCAL_DRINK_ROUNDED, "#F59E0B", "#FEF3C7", "#451A03"
        if any(k in c for k in ("সস্", "সস", "জেলি", "sauce", "jelly", "আচার", "achar")):
            return ft.Icons.RESTAURANT_MENU_ROUNDED, "#DC2626", "#FEE2E2", "#450A0A"
        if any(k in c for k in ("সরিষা তেল", "সয়াবিন তেল", "সয়াবিন তেল", "তেল", "oil", "ghee", "ঘি")):
            return ft.Icons.WATER_DROP_ROUNDED, "#CA8A04", "#FEF9C3", "#422006"
        if any(k in c for k in ("চানাচুর", "মুড়ি", "মুড়ি", "চিপস", "chanachur", "muri", "chip", "snack")):
            return ft.Icons.FASTFOOD_ROUNDED, "#E11D48", "#FFE4E6", "#4C0519"
        if any(k in c for k in ("চকলেট", "কেক", "chocolate", "cake", "candy")):
            return ft.Icons.CAKE_ROUNDED, "#DB2777", "#FCE7F3", "#500724"
        if any(k in c for k in ("মসলা", "মশলা", "spice", "masala")):
            return ft.Icons.SPA_ROUNDED, "#B91C1C", "#FEE2E2", "#450A0A"
        if any(k in c for k in ("পানি", "water")):
            return ft.Icons.WATER_ROUNDED, "#0284C7", "#E0F2FE", "#0C4A6E"
        if any(k in c for k in ("চা", "কফি", "tea", "coffee")):
            return ft.Icons.LOCAL_CAFE_ROUNDED, "#92400E", "#FEF3C7", "#451A03"
        if any(k in c for k in ("চাল", "ডাল", "আটা", "ময়দা", "সুজি", "চিনি", "লবণ", "rice", "dal", "atta", "sugar", "salt")):
            return ft.Icons.GRASS_ROUNDED, "#15803D", "#DCFCE7", "#052E16"
        if any(k in c for k in ("সাবান", "ডিটারজেন্ট", "শ্যাম্পু", "টুথপেস্ট", "soap", "shampoo", "detergent")):
            return ft.Icons.CLEAN_HANDS_ROUNDED, "#9333EA", "#F3E8FF", "#3B0764"
        if any(k in c for k in ("দুধ", "milk", "dairy")):
            return ft.Icons.EGG_ALT_ROUNDED, "#0369A1", "#E0F2FE", "#0C4A6E"
        return ft.Icons.LABEL_OUTLINE_ROUNDED, "#64748B", "#F1F5F9", "#334155"
    def set_cart_exact_qty(self, name, price, new_qty, refresh_ui=False):
        if new_qty <= 0:
            self.cart = [item for item in self.cart if item["name"] != name]
        else:
            found = False
            for item in self.cart:
                if item["name"] == name:
                    item["qty"], item["total"], found = new_qty, new_qty * price, True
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
            typed = self.shop_name.strip().lower()
            suggest_col.controls.clear()
            if typed:
                for m_name, m_phone, m_addr in [(r[1], r[2], r[3]) for r in self.cached_shops if typed in r[1].lower()][:4]:
                    suggest_col.controls.append(ft.Container(padding=6, bgcolor=self.theme["STRIP_BG"], border_radius=6, on_click=lambda e, n=m_name, p=m_phone or "", a=m_addr or "": fill_suggestion(n, p, a), content=ft.Text(f"→ {m_name} ({m_addr or 'No Address'})", size=11, weight=ft.FontWeight.BOLD, color="white" if self.is_dark_mode else self.theme["PRIMARY"])))
            self.page.update()

        def fill_suggestion(n, p, a):
            self.shop_name, self.shop_phone, self.shop_address = n, p, a
            self.show_order_screen()
        field_fill = "#0F172A" if self.is_dark_mode else "#F8FAFC"
        pick_bg = "#1E3A8A" if self.is_dark_mode else "#DBEAFE"
        pick_fg = "#60A5FA" if self.is_dark_mode else "#1D4ED8"
        tf_name = ft.TextField(hint_text="SHOP NAME", value=self.shop_name, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=34, content_padding=ft.padding.symmetric(horizontal=10, vertical=2), expand=True, on_change=on_name_change)
        btn_pick_shop = ft.Container(width=34, height=34, border_radius=8, bgcolor=pick_bg, border=ft.border.all(1, pick_fg), alignment=ft.alignment.center, tooltip="Select Saved Shop", on_click=self._open_shop_selector_dialog, content=ft.Icon(ft.Icons.STORE_MALL_DIRECTORY_ROUNDED, color=pick_fg, size=18))
        tf_phone = ft.TextField(hint_text="Phone", value=self.shop_phone, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12, height=33, content_padding=ft.padding.symmetric(horizontal=10, vertical=2), expand=True, on_change=lambda ev: setattr(self, "shop_phone", ev.control.value))
        tf_addr = ft.TextField(hint_text="Shop Address", value=self.shop_address, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12, height=33, content_padding=ft.padding.symmetric(horizontal=10, vertical=2), expand=True, on_change=lambda ev: setattr(self, "shop_address", ev.control.value))
        shop_card = ft.Container(
            margin=ft.margin.only(left=14, right=14, top=4, bottom=2),
            padding=6,
            bgcolor=self.theme["CARD_BG"],
            border=ft.border.all(1, self.theme["BORDER_COLOR"]),
            border_radius=10,
            content=ft.Column(spacing=4, controls=[ft.Row(spacing=6, controls=[tf_name, btn_pick_shop]), suggest_col, ft.Row(spacing=6, controls=[tf_phone, tf_addr])]),
        )
        search_results_col = ft.Column(spacing=4)

        def on_product_search(ev):
            q = ev.control.value.strip().lower()
            search_results_col.controls.clear()
            if not q:
                self.page.update()
                return
            found_prods = [(r[0], r[1], r[2], r[3]) for r in self.cached_products if q in r[1].lower() or q in r[3].lower()][:6]
            if not found_prods:
                search_results_col.controls.append(ft.Text("No product found.", size=11, color=self.theme["TEXT_MUTED"]))
                self.page.update()
                return
            for pid, pname, pprice, pcat in found_prods:
                cur_q = next((i["qty"] for i in self.cart if i["name"] == pname), 0)
                is_selected = cur_q > 0
                q_tf = ft.TextField(value=str(cur_q), width=46, height=32, text_size=13, text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER, content_padding=ft.padding.symmetric(horizontal=2, vertical=2), bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["ACCENT"] if is_selected else self.theme["BORDER_COLOR"])

                def make_search_handlers(pr_name, pr_price, tf_ctrl):
                    def on_minus(e):
                        try:
                            val = int(tf_ctrl.value.strip() or "0")
                        except ValueError:
                            val = 0
                        self.set_cart_exact_qty(pr_name, pr_price, max(0, val - 1), refresh_ui=True)

                    def on_plus(e):
                        try:
                            val = int(tf_ctrl.value.strip() or "0")
                        except ValueError:
                            val = 0
                        self.set_cart_exact_qty(pr_name, pr_price, val + 1, refresh_ui=True)

                    def on_type(e):
                        raw = tf_ctrl.value.strip()
                        try:
                            new_v = max(0, int(raw)) if raw else 0
                        except ValueError:
                            new_v = 0
                        self.set_cart_exact_qty(pr_name, pr_price, new_v, refresh_ui=False)
                        self.refresh_order_categories_and_bar()

                    return on_minus, on_plus, on_type

                m_fn, p_fn, t_fn = make_search_handlers(pname, pprice, q_tf)
                q_tf.on_change = t_fn
                search_results_col.controls.append(ft.Container(padding=ft.padding.symmetric(horizontal=8, vertical=5), bgcolor=self.theme["HIGHLIGHT_BG"] if is_selected else self.theme["CARD_BG"], border=ft.border.all(1.5 if is_selected else 1, self.theme["ACCENT"] if is_selected else self.theme["SECONDARY"]), border_radius=8, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=1, expand=True, controls=[ft.Text(pname, size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text(f"{pcat} | ৳{pprice:,.0f}", size=10, color=self.theme["TEXT_MUTED"])]), ft.Row(spacing=3, controls=[ft.IconButton(icon=ft.Icons.REMOVE, icon_size=15, width=28, height=28, bgcolor=self.theme["BTN_NEUTRAL"], on_click=m_fn), q_tf, ft.IconButton(icon=ft.Icons.ADD, icon_size=15, width=28, height=28, bgcolor=self.theme["BTN_NEUTRAL"], on_click=p_fn)])])))
            self.page.update()

        prod_search_tf = ft.TextField(hint_text="Search Products", prefix_icon=ft.Icons.SEARCH, bgcolor=self.theme["CARD_BG"], border_color=self.theme["SECONDARY"], border_radius=10, text_size=12.5, height=34, content_padding=ft.padding.symmetric(horizontal=10, vertical=2), on_change=on_product_search)
        cat_lbl_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]
        sel_pill_bg = "#064E3B" if self.is_dark_mode else "#DCFCE7"
        sel_pill = ft.Container(padding=ft.padding.symmetric(horizontal=8, vertical=2), border_radius=12, bgcolor=sel_pill_bg, content=ft.Row(spacing=4, controls=[ft.Container(width=6, height=6, border_radius=3, bgcolor=self.theme["ACCENT"]), ft.Text("Selected", size=10, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])]))
        cat_hdr = ft.Container(padding=ft.padding.only(left=14, right=14, top=3, bottom=4), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Text("Select Category", size=13, weight=ft.FontWeight.BOLD, color=cat_lbl_fg), sel_pill]))
        top_panel = ft.Container(
            bgcolor=self.theme["BG_COLOR"],
            border=ft.border.only(bottom=ft.BorderSide(1, self.theme["BORDER_COLOR"])),
            border_radius=ft.border_radius.only(bottom_left=12, bottom_right=12),
            shadow=ft.BoxShadow(blur_radius=6, color="#12000000", offset=ft.Offset(0, 2)),
            padding=ft.padding.only(bottom=2),
            content=ft.Column(spacing=2, controls=[shop_card, ft.Container(padding=ft.padding.symmetric(horizontal=14, vertical=2), content=ft.Column(spacing=4, controls=[prod_search_tf, search_results_col])), cat_hdr]),
        )
        self.frozen_top.controls.append(top_panel)
        self.refresh_order_categories_and_bar()
        self.page.update()
    def refresh_order_categories_and_bar(self):
        self.body_area.controls.clear()
        self.floating_bottom.controls.clear()

        sub_total = sum(item["total"] for item in self.cart)
        total_items = sum(item["qty"] for item in self.cart)
        disc_val = min(sub_total, max(0.0, self.order_discount))
        net_total = max(0.0, sub_total - disc_val)

        net_total_txt = ft.Text(f"Net: ৳ {net_total:,.0f}", size=14.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])
        sub_info_txt = ft.Text(f"Sub: ৳{sub_total:,.0f} • {total_items} pcs", size=9.5, color=self.theme["TEXT_MUTED"])

        def on_discount_change(ev):
            raw = ev.control.value.strip()
            try:
                self.order_discount = max(0.0, float(raw)) if raw else 0.0
            except ValueError:
                self.order_discount = 0.0
            cur_sub = sum(item["total"] for item in self.cart)
            cur_disc = min(cur_sub, self.order_discount)
            net_total_txt.value = f"Net: ৳ {max(0.0, cur_sub - cur_disc):,.0f}"
            net_total_txt.update()

        disc_tf = ft.TextField(hint_text="Disc (৳)", value=f"{self.order_discount:g}" if self.order_discount > 0 else "", width=78, height=32, text_size=12, keyboard_type=ft.KeyboardType.NUMBER, content_padding=ft.padding.symmetric(horizontal=8, vertical=2), bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], border_radius=8, on_change=on_discount_change)

        self.floating_bottom.controls.append(
            ft.Container(
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.only(top=ft.BorderSide(1, self.theme["BORDER_COLOR"])),
                border_radius=ft.border_radius.only(top_left=12, top_right=12),
                shadow=ft.BoxShadow(blur_radius=6, color="#12000000", offset=ft.Offset(0, -2)),
                padding=ft.padding.symmetric(horizontal=12, vertical=6),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        ft.Column(spacing=0, expand=True, controls=[net_total_txt, sub_info_txt]),
                        disc_tf,
                        ft.Container(bgcolor="#059669", border_radius=8, padding=ft.padding.symmetric(horizontal=14, vertical=7), on_click=self.save_order, content=ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.CHECK_CIRCLE, color="white", size=15), ft.Text("Save", color="white", size=12.5, weight=ft.FontWeight.BOLD)])),
                    ],
                ),
            )
        )
        cart_qty_map = {item["name"]: item["qty"] for item in self.cart}
        cat_selected_qty = {}
        cat_total_items = {}
        for _, pname, _, pcat, _ in self.cached_products:
            cat_total_items[pcat] = cat_total_items.get(pcat, 0) + 1
            if pname in cart_qty_map and cart_qty_map[pname] > 0:
                cat_selected_qty[pcat] = cat_selected_qty.get(pcat, 0) + cart_qty_map[pname]

        categories = sorted(list({r[3] for r in self.cached_products}))
        if not categories:
            self.body_area.controls.append(self._empty_state_card(ft.Icons.CATEGORY_ROUNDED, "No Categories Found", "Add products from Home -> Manage Products first."))
            self.page.update()
            return

        cat_rows = []
        cat_name_fg = "#F8FAFC" if self.is_dark_mode else "#0F172A"
        for i in range(0, len(categories), 2):
            row_btns = []
            for c_name in categories[i : i + 2]:
                sel_pcs = cat_selected_qty.get(c_name, 0)
                is_cat_sel = sel_pcs > 0
                item_cnt = cat_total_items.get(c_name, 0)
                c_icon, c_fg, c_bg_l, c_bg_d = self._get_category_style(c_name)
                box_bg = "#065F46" if (is_cat_sel and self.is_dark_mode) else ("#D1FAE5" if is_cat_sel else (c_bg_d if self.is_dark_mode else c_bg_l))
                icon_box = ft.Container(width=30, height=30, border_radius=8, bgcolor=box_bg, alignment=ft.alignment.center, content=ft.Icon(c_icon, size=16, color=self.theme["ACCENT"] if is_cat_sel else c_fg))
                cnt_lbl = f"{item_cnt} item" if item_cnt == 1 else f"{item_cnt} items"
                badge_ctrl = ft.Container(padding=ft.padding.symmetric(horizontal=8, vertical=2), border_radius=10, bgcolor=self.theme["ACCENT"], content=ft.Text(f"{sel_pcs} pcs added", size=10, weight=ft.FontWeight.BOLD, color="white")) if is_cat_sel else ft.Text(cnt_lbl, size=10.5, color=self.theme["TEXT_MUTED"])
                row_btns.append(
                    ft.Container(
                        expand=True,
                        height=105,
                        padding=8,
                        bgcolor=self.theme["HIGHLIGHT_BG"] if is_cat_sel else self.theme["CARD_BG"],
                        border=ft.border.all(1.6 if is_cat_sel else 1, self.theme["ACCENT"] if is_cat_sel else self.theme["BORDER_COLOR"]),
                        border_radius=12,
                        shadow=ft.BoxShadow(blur_radius=4, color="#0A000000", offset=ft.Offset(0, 1)),
                        alignment=ft.alignment.center,
                        on_click=lambda ev, c=c_name: self.show_category_products_page(c),
                        content=ft.Column(spacing=4, alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[icon_box, ft.Text(c_name, size=14.5, weight=ft.FontWeight.W_700, color=cat_name_fg, text_align=ft.TextAlign.CENTER, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS), badge_ctrl]),
                    )
                )
            if len(row_btns) == 1:
                row_btns.append(ft.Container(expand=True))
            cat_rows.append(ft.Row(spacing=10, controls=row_btns))

        self.body_area.controls.append(ft.Container(padding=ft.padding.only(left=14, right=14, top=8, bottom=10), content=ft.Column(spacing=10, controls=cat_rows)))
        self.page.update()
    def show_category_products_page(self, category_name):
        self.clear_body()
        products = [(r[0], r[1], r[2]) for r in self.cached_products if r[3] == category_name]
        cart_count = sum(item["qty"] for item in self.cart)
        cart_total_amt = sum(item["total"] for item in self.cart)

        pill_bg = "#064E3B" if self.is_dark_mode else "#DCFCE7"
        top_cart_txt = ft.Text(f"Cart: {cart_count} pcs", size=11.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])
        top_cart_pill = ft.Container(
            padding=ft.padding.symmetric(horizontal=10, vertical=4),
            border_radius=12,
            bgcolor=pill_bg,
            border=ft.border.all(1, self.theme["ACCENT"]),
            content=top_cart_txt,
        )
        cat_hdr = ft.Container(
            padding=ft.padding.only(left=14, right=14, top=8, bottom=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
                controls=[
                    self._back_btn(self.show_order_screen),
                    ft.Column(
                        spacing=1,
                        expand=True,
                        controls=[
                            ft.Text(category_name, size=16, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ft.Text(f"{len(products)} items", size=10.5, color=self.theme["TEXT_MUTED"]),
                        ],
                    ),
                    top_cart_pill,
                ],
            ),
        )
        self.frozen_top.controls.extend([cat_hdr, ft.Divider(height=1, color=self.theme["BORDER_COLOR"])])
        bot_summary_txt = ft.Text(f"Cart: {cart_count} pcs • ৳ {cart_total_amt:,.0f}", size=13.5, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])
        bot_sub_txt = ft.Text(f"Category: {category_name}", size=10, color=self.theme["TEXT_MUTED"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        self.floating_bottom.controls.append(
            ft.Container(
                bgcolor=self.theme["CARD_BG"],
                border=ft.border.only(top=ft.BorderSide(1, self.theme["BORDER_COLOR"])),
                border_radius=ft.border_radius.only(top_left=12, top_right=12),
                padding=ft.padding.symmetric(horizontal=14, vertical=6),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(spacing=1, expand=True, controls=[bot_summary_txt, bot_sub_txt]),
                        ft.Container(
                            bgcolor="#059669",
                            border_radius=8,
                            padding=ft.padding.symmetric(horizontal=16, vertical=8),
                            on_click=self.show_order_screen,
                            content=ft.Row(spacing=4, controls=[ft.Icon(ft.Icons.CHECK_CIRCLE, color="white", size=15), ft.Text("Done", color="white", size=13, weight=ft.FontWeight.BOLD)]),
                        ),
                    ],
                ),
            )
        )

        cart_lookup = {item["name"]: item["qty"] for item in self.cart}
        price_pill_bg = "#1E3A8A" if self.is_dark_mode else "#EFF6FF"
        price_pill_fg = "#93C5FD" if self.is_dark_mode else "#1D4ED8"
        plus_bg = "#064E3B" if self.is_dark_mode else "#DCFCE7"

        for pid, name, price in products:
            current_qty = cart_lookup.get(name, 0)
            is_sel = current_qty > 0
            qty_tf = ft.TextField(value=str(current_qty), width=46, height=32, text_size=13.5, text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER, content_padding=ft.padding.symmetric(horizontal=2, vertical=2), bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["ACCENT"] if is_sel else self.theme["BORDER_COLOR"], border_radius=8)
            sub_amt_txt = ft.Text(f"= ৳ {current_qty * price:,.0f}" if is_sel else "", size=11, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"])
            card_box = ft.Container(margin=ft.margin.symmetric(horizontal=14, vertical=3), padding=ft.padding.symmetric(horizontal=11, vertical=8), bgcolor=self.theme["HIGHLIGHT_BG"] if is_sel else self.theme["CARD_BG"], border=ft.border.all(1.5 if is_sel else 1, self.theme["ACCENT"] if is_sel else self.theme["BORDER_COLOR"]), border_radius=10)
            def make_handlers(p_name, p_price, q_control, s_txt, c_box, init_sel):
                state = {"sel": init_sel}

                def sync_ui(new_v):
                    sel = new_v > 0
                    if sel != state["sel"]:
                        state["sel"] = sel
                        c_box.bgcolor = self.theme["HIGHLIGHT_BG"] if sel else self.theme["CARD_BG"]
                        c_box.border = ft.border.all(1.5 if sel else 1, self.theme["ACCENT"] if sel else self.theme["BORDER_COLOR"])
                        q_control.border_color = self.theme["ACCENT"] if sel else self.theme["BORDER_COLOR"]
                    s_txt.value = f"= ৳ {new_v * p_price:,.0f}" if sel else ""
                    self.set_cart_exact_qty(p_name, p_price, new_v, refresh_ui=False)
                    tot_q = sum(i["qty"] for i in self.cart)
                    tot_a = sum(i["total"] for i in self.cart)
                    top_cart_txt.value = f"Cart: {tot_q} pcs"
                    bot_summary_txt.value = f"Cart: {tot_q} pcs • ৳ {tot_a:,.0f}"
                    c_box.update()
                    top_cart_txt.update()
                    bot_summary_txt.update()

                def on_minus(e):
                    try:
                        cur = int(q_control.value.strip() or "0")
                    except ValueError:
                        cur = 0
                    new_v = max(0, cur - 1)
                    q_control.value = str(new_v)
                    sync_ui(new_v)

                def on_plus(e):
                    try:
                        cur = int(q_control.value.strip() or "0")
                    except ValueError:
                        cur = 0
                    new_v = cur + 1
                    q_control.value = str(new_v)
                    sync_ui(new_v)

                def on_type(e):
                    raw = q_control.value.strip()
                    try:
                        new_v = max(0, int(raw)) if raw else 0
                    except ValueError:
                        new_v = 0
                    sync_ui(new_v)

                return on_minus, on_plus, on_type

            minus_fn, plus_fn, type_fn = make_handlers(name, price, qty_tf, sub_amt_txt, card_box, is_sel)
            qty_tf.on_change = type_fn
            price_pill = ft.Container(padding=ft.padding.symmetric(horizontal=7, vertical=1.5), border_radius=6, bgcolor=price_pill_bg, content=ft.Text(f"৳ {price:,.0f}", size=11, weight=ft.FontWeight.BOLD, color=price_pill_fg))
            card_box.content = ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Column(spacing=4, expand=True, controls=[ft.Text(name, size=13, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], max_lines=2, overflow=ft.TextOverflow.ELLIPSIS), ft.Row(spacing=6, controls=[price_pill, sub_amt_txt])]),
                    ft.Row(spacing=4, controls=[ft.IconButton(icon=ft.Icons.REMOVE, icon_size=16, width=32, height=32, bgcolor=self.theme["BTN_NEUTRAL"], on_click=minus_fn), qty_tf, ft.IconButton(icon=ft.Icons.ADD, icon_size=16, icon_color=self.theme["ACCENT"], bgcolor=plus_bg, width=32, height=32, on_click=plus_fn)]),
                ],
            )
            self.body_area.controls.append(card_box)
        self.page.update()

    def save_order(self, e=None):
        shop, phone, addr = self.shop_name.strip(), self.shop_phone.strip(), self.shop_address.strip()
        if not shop:
            self.show_snack("Please enter SHOP NAME!", is_error=True)
            return
        if not self.cart:
            self.show_snack("Please add at least one product!", is_error=True)
            return
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            sub_total = sum(item["total"] for item in self.cart)
            disc_val = min(sub_total, max(0.0, self.order_discount))
            for item in self.cart:
                self.cursor.execute("INSERT INTO orders (shop_name, shop_phone, shop_address, product_name, quantity, total_price, order_date, discount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (shop, phone, addr, item["name"], item["qty"], item["total"], today, disc_val))
            self.cursor.execute("INSERT OR IGNORE INTO shops (name, phone, address, area) VALUES (?, ?, ?, ?)", (shop, phone, addr, ""))
            self.conn.commit()
            self.refresh_memory_cache()
            self.cart.clear()
            self.shop_name, self.shop_phone, self.shop_address, self.order_discount = "", "", "", 0.0
            self.orders_filter_date = today
            self.show_orders_list_screen()
            self.show_snack("Order saved successfully!")
        except Exception as ex:
            self.show_info_dialog("Database Error", f"Could not save order: {ex}")
