from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

# Ensure project root is importable when running:
# streamlit run app\streamlit_app.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from app.pages.books_page import render_books_page
from app.pages.create_order_page import render_create_order_page
from app.pages.customers_page import render_customers_page
from app.pages.export_page import render_export_page
from app.pages.orders_page import render_orders_page
from app.pages.revenue_page import render_revenue_page
from app.shared.exceptions import ValidationError


APP_TITLE = "Mini Book Sales Manager"
APP_SUBTITLE = "Demo quản lý bán sách nhỏ bằng Python + Streamlit"

MENU_BOOKS = "Quản lý sách"
MENU_CUSTOMERS = "Khách hàng"
MENU_CREATE_ORDER = "Tạo đơn"
MENU_ORDER_LIST = "Danh sách đơn"
MENU_REVENUE = "Doanh thu"
MENU_EXPORT = "Xuất Excel"

MENU_OPTIONS: tuple[str, ...] = (
    MENU_BOOKS,
    MENU_CUSTOMERS,
    MENU_CREATE_ORDER,
    MENU_ORDER_LIST,
    MENU_REVENUE,
    MENU_EXPORT,
)


def initialize_database() -> None:
    """
    Initialize database tables when the Streamlit app starts.

    This now respects INIT_DB_ON_STARTUP from config through
    app.infrastructure.database.init_db_if_enabled().
    """
    from app.infrastructure.database import init_db_if_enabled

    init_db_if_enabled()


def get_menu_options() -> list[str]:
    return list(MENU_OPTIONS)


def render_app_header() -> None:
    st.title(APP_TITLE)
    st.caption(APP_SUBTITLE)


PAGE_RENDERERS: dict[str, Callable[[], None]] = {
    MENU_BOOKS: render_books_page,
    MENU_CUSTOMERS: render_customers_page,
    MENU_CREATE_ORDER: render_create_order_page,
    MENU_ORDER_LIST: render_orders_page,
    MENU_REVENUE: render_revenue_page,
    MENU_EXPORT: render_export_page,
}


def render_sidebar() -> str:
    st.sidebar.title("Menu")
    st.sidebar.caption("Chọn chức năng")

    selected_menu = st.sidebar.radio(
        label="Điều hướng",
        options=get_menu_options(),
        index=0,
    )

    return selected_menu


def dispatch_page(selected_menu: str) -> None:
    renderer = PAGE_RENDERERS.get(selected_menu)

    if renderer is None:
        raise ValidationError(f"Menu không hợp lệ: {selected_menu}")

    renderer()


def render_app() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    initialize_database()
    render_app_header()

    selected_menu = render_sidebar()
    dispatch_page(selected_menu)


if __name__ == "__main__":
    render_app()