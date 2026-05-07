from __future__ import annotations

import pytest

import app.streamlit_app as streamlit_app
from app.shared.exceptions import ValidationError


class FakeSidebar:
    def __init__(self, fake_streamlit):
        self.fake_streamlit = fake_streamlit

    def title(self, text):
        self.fake_streamlit.calls.append(("sidebar.title", text))

    def caption(self, text):
        self.fake_streamlit.calls.append(("sidebar.caption", text))

    def radio(self, label, options, index=0):
        self.fake_streamlit.calls.append(
            ("sidebar.radio", label, list(options), index)
        )

        if self.fake_streamlit.selected_menu is not None:
            return self.fake_streamlit.selected_menu

        return list(options)[index]


class FakeStreamlit:
    def __init__(self, selected_menu=None):
        self.selected_menu = selected_menu
        self.calls = []
        self.sidebar = FakeSidebar(self)

    def set_page_config(self, **kwargs):
        self.calls.append(("set_page_config", kwargs))

    def title(self, text):
        self.calls.append(("title", text))

    def caption(self, text):
        self.calls.append(("caption", text))

    def header(self, text):
        self.calls.append(("header", text))

    def info(self, text):
        self.calls.append(("info", text))

    def markdown(self, text):
        self.calls.append(("markdown", text))


def test_get_menu_options_returns_expected_order():
    assert streamlit_app.get_menu_options() == [
        "Quản lý sách",
        "Khách hàng",
        "Tạo đơn",
        "Danh sách đơn",
        "Doanh thu",
        "Xuất Excel",
    ]


def test_render_sidebar_returns_selected_menu(monkeypatch):
    fake_st = FakeStreamlit(selected_menu="Doanh thu")

    monkeypatch.setattr(streamlit_app, "st", fake_st)

    selected_menu = streamlit_app.render_sidebar()

    assert selected_menu == "Doanh thu"

    assert (
        "sidebar.radio",
        "Điều hướng",
        [
            "Quản lý sách",
            "Khách hàng",
            "Tạo đơn",
            "Danh sách đơn",
            "Doanh thu",
            "Xuất Excel",
        ],
        0,
    ) in fake_st.calls


def test_dispatch_page_calls_books_page_renderer(monkeypatch):
    called = {
        "books": False,
    }

    def fake_render_books_page():
        called["books"] = True

    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_BOOKS,
        fake_render_books_page,
    )

    streamlit_app.dispatch_page("Quản lý sách")

    assert called["books"] is True


def test_dispatch_page_calls_customers_page_renderer(monkeypatch):
    called = {
        "customers": False,
    }

    def fake_render_customers_page():
        called["customers"] = True

    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_CUSTOMERS,
        fake_render_customers_page,
    )

    streamlit_app.dispatch_page("Khách hàng")

    assert called["customers"] is True


def test_dispatch_page_calls_create_order_page_renderer(monkeypatch):
    called = {
        "create_order": False,
    }

    def fake_render_create_order_page():
        called["create_order"] = True

    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_CREATE_ORDER,
        fake_render_create_order_page,
    )

    streamlit_app.dispatch_page("Tạo đơn")

    assert called["create_order"] is True


def test_dispatch_page_calls_orders_page_renderer(monkeypatch):
    called = {
        "orders": False,
    }

    def fake_render_orders_page():
        called["orders"] = True

    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_ORDER_LIST,
        fake_render_orders_page,
    )

    streamlit_app.dispatch_page("Danh sách đơn")

    assert called["orders"] is True


def test_dispatch_page_calls_revenue_page_renderer(monkeypatch):
    called = {
        "revenue": False,
    }

    def fake_render_revenue_page():
        called["revenue"] = True

    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_REVENUE,
        fake_render_revenue_page,
    )

    streamlit_app.dispatch_page("Doanh thu")

    assert called["revenue"] is True


def test_dispatch_page_calls_export_page_renderer(monkeypatch):
    called = {
        "export": False,
    }

    def fake_render_export_page():
        called["export"] = True

    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_EXPORT,
        fake_render_export_page,
    )

    streamlit_app.dispatch_page("Xuất Excel")

    assert called["export"] is True


def test_dispatch_page_rejects_invalid_menu():
    with pytest.raises(ValidationError) as exc_info:
        streamlit_app.dispatch_page("Menu không tồn tại")

    assert "Menu không hợp lệ" in str(exc_info.value)


def test_render_app_calls_database_init_and_renders_selected_page(monkeypatch):
    fake_st = FakeStreamlit(selected_menu="Xuất Excel")

    init_db_called = {
        "value": False,
    }
    export_page_called = {
        "value": False,
    }

    def fake_initialize_database():
        init_db_called["value"] = True

    def fake_render_export_page():
        export_page_called["value"] = True
        fake_st.header("Xuất Excel")

    monkeypatch.setattr(streamlit_app, "st", fake_st)
    monkeypatch.setattr(
        streamlit_app,
        "initialize_database",
        fake_initialize_database,
    )
    monkeypatch.setitem(
        streamlit_app.PAGE_RENDERERS,
        streamlit_app.MENU_EXPORT,
        fake_render_export_page,
    )

    streamlit_app.render_app()

    assert init_db_called["value"] is True
    assert export_page_called["value"] is True

    assert fake_st.calls[0][0] == "set_page_config"
    assert ("title", "Mini Book Sales Manager") in fake_st.calls
    assert ("header", "Xuất Excel") in fake_st.calls