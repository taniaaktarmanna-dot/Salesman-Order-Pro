import flet as ft
import traceback
from datetime import datetime
from theme import LIGHT_THEME
from db_mixin import DatabaseMixin
from ui_helpers import UIHelpersMixin
from home_report_views import HomeReportMixin
from shop_order_views import ShopOrderMixin
from memo_godown_views import MemoGodownMixin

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


class SalesmanOrderAppPro(
    DatabaseMixin,
    UIHelpersMixin,
    HomeReportMixin,
    ShopOrderMixin,
    MemoGodownMixin,
):
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "EasyOrder"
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

        self.cached_products = []
        self.cached_shops = []

        now_dt = datetime.now()
        today_str = now_dt.strftime("%Y-%m-%d")
        self.orders_filter_date = today_str
        self.summary_filter_date = today_str
        self.report_filter_month = now_dt.strftime("%Y-%m")
        self.report_tab = "products"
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
