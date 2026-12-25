import flet as ft
from datetime import datetime, timedelta
from theme import LIGHT_THEME, DARK_THEME


class UIHelpersMixin:
    def _open_overlay(self, ctrl):
        if isinstance(ctrl, ft.AlertDialog):
            self.page.overlay[:] = [c for c in self.page.overlay if not isinstance(c, ft.AlertDialog)]
        else:
            self.page.overlay[:] = [c for c in self.page.overlay if getattr(c, "open", False)]
        self.page.overlay.append(ctrl)
        ctrl.open = True
        self.page.update()

    def _close_dialog(self, dlg, update_ui=True):
        dlg.open = False
        if dlg in self.page.overlay:
            self.page.overlay.remove(dlg)
        if update_ui:
            self.page.update()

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
                    ft.Text(title, size=14, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"], text_align=ft.TextAlign.CENTER),
                    ft.Text(subtitle, size=11, color=self.theme["TEXT_MUTED"], text_align=ft.TextAlign.CENTER),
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
            self._close_dialog(dlg)

        tf = ft.TextField(value=text, multiline=True, read_only=True, min_lines=7, max_lines=13, text_size=12)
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
                    ft.Text("Select & Copy below to share or print via RawBT:", size=11, color=self.theme["TEXT_MUTED"]),
                    tf,
                ],
            ),
            actions=[ft.ElevatedButton("Close", bgcolor=self.theme["PRIMARY"], color="white", on_click=close_dlg)],
        )
        self._open_overlay(dlg)
    def send_to_bluetooth_printer(self, receipt_text, title="Print Receipt"):
        self.show_print_preview_dialog(f"{title} / Share", receipt_text)

    def show_snack(self, msg, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(msg, color="white", weight=ft.FontWeight.BOLD),
            bgcolor=self.theme["DANGER"] if is_error else self.theme["ACCENT"],
            duration=2000,
        )
        self._open_overlay(snack)

    def show_info_dialog(self, title, message):
        def close_dlg(e):
            self._close_dialog(dlg)

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text(title, weight=ft.FontWeight.BOLD),
            content=ft.Text(message),
            actions=[ft.TextButton("OK", on_click=close_dlg)],
        )
        self._open_overlay(dlg)

    def show_confirm_dialog(self, title, message, on_yes, yes_color=None):
        def handle_yes(e):
            self._close_dialog(dlg)
            on_yes()

        def handle_no(e):
            self._close_dialog(dlg)

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=16, vertical=8),
            actions_padding=ft.padding.only(left=16, right=16, top=4, bottom=8),
            title=ft.Text(title, weight=ft.FontWeight.BOLD),
            content=ft.Text(message),
            actions=[
                ft.TextButton("No", on_click=handle_no),
                ft.ElevatedButton("Yes", bgcolor=yes_color if yes_color else self.theme["DANGER"], color="white", on_click=handle_yes),
            ],
        )
        self._open_overlay(dlg)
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
            self._close_dialog(dlg, update_ui=False)
            on_select_callback(chosen)

        def apply_custom(ev):
            try:
                y = int(yr_tf.value.strip())
                m = int(mo_tf.value.strip())
                d = int(dy_tf.value.strip())
                chosen = datetime(y, m, d).strftime("%Y-%m-%d")
                self._close_dialog(dlg, update_ui=False)
                on_select_callback(chosen)
            except Exception:
                self.show_snack("Invalid date! Check Year, Month, Day.", is_error=True)

        def close_dlg(ev):
            self._close_dialog(dlg)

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
                            ft.Container(expand=True, bgcolor=self.theme["ACCENT"], border_radius=6, padding=ft.padding.symmetric(vertical=10, horizontal=4), alignment=ft.alignment.center, on_click=lambda e: pick_quick(0), content=ft.Text("Today", color="white", size=12, weight=ft.FontWeight.BOLD)),
                            ft.Container(expand=True, bgcolor=self.theme["SECONDARY"], border_radius=6, padding=ft.padding.symmetric(vertical=10, horizontal=4), alignment=ft.alignment.center, on_click=lambda e: pick_quick(1), content=ft.Text("Yesterday", color="white", size=12, weight=ft.FontWeight.BOLD)),
                        ],
                    ),
                    ft.Text("Or enter custom date:", size=12, color=self.theme["TEXT_MUTED"]),
                    ft.Row(spacing=6, controls=[yr_tf, mo_tf, dy_tf]),
                ],
            ),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Apply", bgcolor=self.theme["PRIMARY"], color="white", on_click=apply_custom)],
        )
        self._open_overlay(dlg)
    def open_month_picker(self, current_month_str, on_select_callback):
        try:
            dt = datetime.strptime(current_month_str, "%Y-%m")
        except ValueError:
            dt = datetime.now()

        yr_tf = ft.TextField(label="Year", value=str(dt.year), width=110, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)
        mo_tf = ft.TextField(label="Month (01-12)", value=f"{dt.month:02d}", width=110, keyboard_type=ft.KeyboardType.NUMBER, text_size=13)

        def pick_this_month(ev):
            chosen = datetime.now().strftime("%Y-%m")
            self._close_dialog(dlg, update_ui=False)
            on_select_callback(chosen)

        def pick_last_month(ev):
            first_of_this = datetime.now().replace(day=1)
            last_m = (first_of_this - timedelta(days=1)).strftime("%Y-%m")
            self._close_dialog(dlg, update_ui=False)
            on_select_callback(last_m)

        def apply_custom(ev):
            try:
                y = int(yr_tf.value.strip())
                m = int(mo_tf.value.strip())
                chosen = datetime(y, m, 1).strftime("%Y-%m")
                self._close_dialog(dlg, update_ui=False)
                on_select_callback(chosen)
            except Exception:
                self.show_snack("Invalid month! Enter valid Year & Month (1-12).", is_error=True)

        def close_dlg(ev):
            self._close_dialog(dlg)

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
                            ft.Container(expand=True, bgcolor=self.theme["ACCENT"], border_radius=6, padding=ft.padding.symmetric(vertical=10, horizontal=4), alignment=ft.alignment.center, on_click=pick_this_month, content=ft.Text("This Month", color="white", size=12, weight=ft.FontWeight.BOLD)),
                            ft.Container(expand=True, bgcolor=self.theme["SECONDARY"], border_radius=6, padding=ft.padding.symmetric(vertical=10, horizontal=4), alignment=ft.alignment.center, on_click=pick_last_month, content=ft.Text("Last Month", color="white", size=12, weight=ft.FontWeight.BOLD)),
                        ],
                    ),
                    ft.Text("Or enter custom month:", size=12, color=self.theme["TEXT_MUTED"]),
                    ft.Row(spacing=8, controls=[yr_tf, mo_tf]),
                ],
            ),
            actions=[ft.TextButton("Cancel", on_click=close_dlg), ft.ElevatedButton("Apply", bgcolor=self.theme["PRIMARY"], color="white", on_click=apply_custom)],
        )
        self._open_overlay(dlg)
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
        u_tf = ft.TextField(label="Username", prefix_icon=ft.Icons.PERSON, bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=14)
        p_tf = ft.TextField(label="Password", prefix_icon=ft.Icons.LOCK, password=True, can_reveal_password=True, bgcolor=self.theme["ENTRY_BG"], border_color=self.theme["BORDER_COLOR"], text_size=14)

        def do_login(ev):
            u_val = u_tf.value.strip()
            p_val = p_tf.value.strip()
            if not u_val or not p_val:
                self.show_snack("Enter both Username and Password!", is_error=True)
                return
            self.cursor.execute("SELECT id FROM admin_auth WHERE username=? AND password=?", (u_val, p_val))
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
                    ft.Text("EasyOrder", size=22, weight=ft.FontWeight.BOLD, color=title_fg),
                    ft.Text("Admin Login", size=12, color=self.theme["TEXT_MUTED"]),
                    u_tf,
                    p_tf,
                    ft.ElevatedButton("Login", bgcolor=self.theme["PRIMARY"], color="white", width=320, on_click=do_login),
                ],
            ),
        )
        self.body_area.controls.extend([top_bar, ft.Container(expand=True, alignment=ft.alignment.center, content=login_card)])
        self.page.update()
    def open_settings_dialog(self, e=None):
        self.cursor.execute("SELECT username FROM admin_auth LIMIT 1")
        row = self.cursor.fetchone()
        cur_user = row[0] if row else "admin"
        login_state = [self.get_login_required()]
        knob_color = "#FFFFFF" if self.is_dark_mode else "#111827"
        track_border = "#FFFFFF" if self.is_dark_mode else "#111827"

        switch_knob = ft.Container(width=18, height=18, border_radius=9, bgcolor="white" if login_state[0] else knob_color)
        switch_row = ft.Row(alignment=ft.MainAxisAlignment.END if login_state[0] else ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[switch_knob])
        switch_pill = ft.Container(width=50, height=26, border_radius=13, padding=ft.padding.symmetric(horizontal=3), bgcolor=self.theme["ACCENT"] if login_state[0] else "transparent", border=ft.border.all(2, self.theme["ACCENT"] if login_state[0] else track_border), content=switch_row)
        switch_status_txt = ft.Text("ON" if login_state[0] else "OFF", size=11, weight=ft.FontWeight.BOLD, color=self.theme["ACCENT"] if login_state[0] else self.theme["TEXT_MUTED"])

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
        cur_m_target = self.get_monthly_total_target()
        if cur_m_target > 0:
            target_str = str(int(cur_m_target)) if cur_m_target.is_integer() else f"{cur_m_target:.2f}".rstrip("0").rstrip(".")
        else:
            target_str = ""
        field_fill = "#0F172A" if self.is_dark_mode else "#FFFFFF"
        total_target_tf = ft.TextField(label="Total Target (৳)", value=target_str, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, keyboard_type=ft.KeyboardType.NUMBER, text_size=12.5, height=38, expand=True, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))

        def save_total_target(ev):
            try:
                t_val = max(0.0, float(total_target_tf.value.strip() or "0"))
                self.set_monthly_total_target(t_val)
                self._close_dialog(dlg, update_ui=False)
                self.show_home_screen()
                self.show_snack(f"Total Target set to ৳ {t_val:,.0f}!")
            except Exception:
                self.show_snack("Enter a valid amount!", is_error=True)
        old_pass_tf = ft.TextField(label="Old Password *", password=True, can_reveal_password=True, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        new_user_tf = ft.TextField(label="New Username *", value=cur_user, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))
        new_pass_tf = ft.TextField(label="New Password *", password=True, can_reveal_password=True, bgcolor=field_fill, border_color=self.theme["BORDER_COLOR"], border_radius=8, text_size=12.5, height=38, content_padding=ft.padding.symmetric(horizontal=10, vertical=4))

        def save_credentials(ev):
            old_p, new_u, new_p = old_pass_tf.value.strip(), new_user_tf.value.strip(), new_pass_tf.value.strip()
            if not old_p or not new_u or not new_p:
                self.show_snack("Please fill all fields!", is_error=True)
                return
            self.cursor.execute("SELECT id, password FROM admin_auth LIMIT 1")
            auth_row = self.cursor.fetchone()
            if not auth_row or auth_row[1] != old_p:
                self.show_snack("Old password is incorrect!", is_error=True)
                return
            self.cursor.execute("UPDATE admin_auth SET username=?, password=? WHERE id=?", (new_u, new_p, auth_row[0]))
            self.conn.commit()
            self._close_dialog(dlg)
            self.show_snack("Username & Password updated!")

        def close_dlg(ev):
            self._close_dialog(dlg)

        def tinted_btn(label, icon_name, fg, bg_l, bg_d, fn):
            return ft.Container(
                expand=True,
                height=34,
                padding=ft.padding.symmetric(horizontal=4),
                bgcolor=bg_d if self.is_dark_mode else bg_l,
                border=ft.border.all(1.2, fg),
                border_radius=8,
                alignment=ft.alignment.center,
                on_click=fn,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=3,
                    controls=[
                        ft.Icon(icon_name, color=fg, size=14),
                        ft.Text(label, color=fg, size=10, weight=ft.FontWeight.BOLD, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ],
                ),
            )

        sec_bg = "#0F172A" if self.is_dark_mode else "#F8FAFC"
        sec_border = self.theme["BORDER_COLOR"]
        hdr_fg = "#60A5FA" if self.is_dark_mode else self.theme["PRIMARY"]

        login_switch_box = ft.Container(
            padding=ft.padding.symmetric(horizontal=10, vertical=7),
            bgcolor=sec_bg,
            border=ft.border.all(1, sec_border),
            border_radius=10,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(spacing=1, expand=True, controls=[ft.Text("App Lock / Login", size=12, weight=ft.FontWeight.BOLD, color=self.theme["TEXT_DARK"]), ft.Text("OFF = Direct Open, ON = Ask Login", size=10, color=self.theme["TEXT_MUTED"])]),
                    ft.Row(spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[switch_status_txt, switch_pill]),
                ],
            ),
        )

        backup_box = ft.Container(
            padding=9,
            bgcolor=sec_bg,
            border=ft.border.all(1, sec_border),
            border_radius=10,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(spacing=5, controls=[ft.Icon(ft.Icons.CLOUD_SYNC_ROUNDED, size=14, color=hdr_fg), ft.Text("Offline Data Backup", size=11, weight=ft.FontWeight.BOLD, color=hdr_fg)]),
                    ft.Row(
                        spacing=6,
                        controls=[
                            tinted_btn("Export Backup", ft.Icons.UPLOAD_FILE_ROUNDED, "#2563EB", "#DBEAFE", "#1E3A8A", self.export_full_offline_backup),
                            tinted_btn("Restore Backup", ft.Icons.RESTORE_ROUNDED, "#D97706", "#FEF3C7", "#451A03", self.restore_offline_backup),
                        ],
                    ),
                ],
            ),
        )

        target_box = ft.Container(
            padding=9,
            bgcolor=sec_bg,
            border=ft.border.all(1, sec_border),
            border_radius=10,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(spacing=5, controls=[ft.Icon(ft.Icons.TRACK_CHANGES_ROUNDED, size=14, color=hdr_fg), ft.Text("Monthly Sales Target", size=11, weight=ft.FontWeight.BOLD, color=hdr_fg)]),
                    ft.Row(
                        spacing=6,
                        controls=[
                            total_target_tf,
                            ft.Container(height=38, padding=ft.padding.symmetric(horizontal=14), bgcolor=self.theme["PRIMARY"], border_radius=8, alignment=ft.alignment.center, on_click=save_total_target, content=ft.Text("Set", color="white", size=12, weight=ft.FontWeight.BOLD)),
                        ],
                    ),
                ],
            ),
        )

        cred_box = ft.Container(
            padding=9,
            bgcolor=sec_bg,
            border=ft.border.all(1, sec_border),
            border_radius=10,
            content=ft.Column(
                spacing=7,
                controls=[
                    ft.Row(spacing=5, controls=[ft.Icon(ft.Icons.ADMIN_PANEL_SETTINGS_ROUNDED, size=14, color=hdr_fg), ft.Text("Change Login Credentials", size=11, weight=ft.FontWeight.BOLD, color=hdr_fg)]),
                    old_pass_tf,
                    new_user_tf,
                    new_pass_tf,
                    ft.Container(height=36, bgcolor=self.theme["ACCENT"], border_radius=8, alignment=ft.alignment.center, on_click=save_credentials, content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=5, controls=[ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color="white", size=15), ft.Text("Update Login Info", color="white", size=12, weight=ft.FontWeight.BOLD)])),
                ],
            ),
        )

        dlg = ft.AlertDialog(
            title_padding=ft.padding.only(left=16, right=16, top=12, bottom=4),
            content_padding=ft.padding.symmetric(horizontal=14, vertical=4),
            actions_padding=ft.padding.only(left=14, right=14, top=0, bottom=8),
            title=ft.Row(spacing=6, controls=[ft.Icon(ft.Icons.SETTINGS_ROUNDED, color=hdr_fg, size=20), ft.Text("Admin Settings", size=15.5, weight=ft.FontWeight.BOLD)]),
            content=ft.Column(
                tight=True,
                width=295,
                spacing=7,
                controls=[login_switch_box, backup_box, target_box, cred_box],
            ),
            actions=[ft.TextButton("Close", on_click=close_dlg)],
        )
        self._open_overlay(dlg)
