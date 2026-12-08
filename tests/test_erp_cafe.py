"""Test phần đọc ERP Cà phê trên một database nhỏ dựng sẵn (cùng cấu trúc bảng với ERP)."""
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bot"))
import erp_cafe  # noqa: E402

TODAY = date(2026, 12, 10)  # thứ Năm

SCHEMA = """
CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, kind TEXT, base_unit TEXT, buy_unit TEXT,
                    buy_factor_milli INTEGER, min_qty_milli INTEGER, active INTEGER);
CREATE TABLE item_balances (item_id INTEGER PRIMARY KEY, qty_milli INTEGER, value INTEGER);
CREATE TABLE stock_moves (id INTEGER PRIMARY KEY, item_id INTEGER, at TEXT, kind TEXT, value INTEGER);
CREATE TABLE orders (id INTEGER PRIMARY KEY, created_at TEXT, status TEXT, payment TEXT,
                     subtotal INTEGER, discount INTEGER, total INTEGER, cost INTEGER);
CREATE TABLE order_lines (id INTEGER PRIMARY KEY, order_id INTEGER, size_id INTEGER, product_name TEXT,
                          size TEXT, qty INTEGER, amount INTEGER, cost INTEGER);
"""


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = tmp_path / "cafe.db"
    c = sqlite3.connect(path)
    c.executescript(SCHEMA)
    c.executemany("INSERT INTO items VALUES (?,?,?,?,?,?,?,1)", [
        (1, "Cà phê bột", "nguyen_lieu", "g", "gói", 500000, 1000000),   # tồn 400g < tối thiểu 1000g
        (2, "Ly nhựa", "bao_bi", "cái", "cây", 50000, 20000),
    ])
    c.executemany("INSERT INTO item_balances VALUES (?,?,?)", [(1, 400000, 80000), (2, 197000, 98500)])
    c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)", [
        (1, "2026-12-10 08:00:00", "da_ban", "tien_mat", 50000, 0, 50000, 20000),
        (2, "2026-12-10 09:00:00", "da_ban", "chuyen_khoan", 35000, 5000, 30000, 12000),
        (3, "2026-12-10 10:00:00", "da_huy", "tien_mat", 99000, 0, 99000, 1),       # đơn huỷ: không tính
        (4, "2026-12-09 15:00:00", "da_ban", "tien_mat", 25000, 0, 25000, 8000),    # hôm qua
    ])
    c.executemany("INSERT INTO order_lines VALUES (?,?,?,?,?,?,?,?)", [
        (1, 1, 1, "Cà phê sữa đá", "M", 2, 50000, 20000),
        (2, 2, 2, "Cà phê muối", "", 1, 35000, 12000),
        (3, 3, 1, "Cà phê sữa đá", "M", 9, 99000, 1),
        (4, 4, 1, "Cà phê sữa đá", "M", 1, 25000, 8000),
    ])
    c.commit()
    c.close()
    monkeypatch.setenv("CAFE_DB", str(path))
    return path


def test_period_words():
    assert erp_cafe.period("", TODAY)[:2] == (TODAY, TODAY)
    assert erp_cafe.period("Hôm qua", TODAY)[:2] == (date(2026, 12, 9),) * 2
    assert erp_cafe.period("tuần này", TODAY)[:2] == (date(2026, 12, 7), TODAY)
    assert erp_cafe.period("tuantruoc", TODAY)[:2] == (date(2026, 11, 30), date(2026, 12, 6))
    assert erp_cafe.period("tháng trước", TODAY)[:2] == (date(2026, 11, 1), date(2026, 11, 30))
    assert erp_cafe.period("xyz", TODAY, default="thang")[:2] == (date(2026, 12, 1), TODAY)


def test_revenue_skips_cancelled_orders(db):
    text = erp_cafe.revenue_text("homnay", TODAY)
    assert "Số đơn: 2" in text
    assert "Doanh thu: 80.000đ" in text
    assert "Lãi gộp: 48.000đ" in text
    assert "Tiền mặt: 50.000đ | Chuyển khoản: 30.000đ" in text


def test_products_ranked(db):
    text = erp_cafe.products_text("homnay", TODAY)
    assert text.index("Cà phê sữa đá (M): 2 ly") < text.index("Cà phê muối: 1 ly")


def test_stock_and_to_buy(db):
    assert "Tổng giá trị kho: 178.500đ" in erp_cafe.stock_text()
    to_buy = erp_cafe.stock_text(only_low=True)
    assert "Cà phê bột: còn 400 g" in to_buy and "mua ít nhất 2 gói" in to_buy
    assert "Ly nhựa" not in to_buy


def test_keyword_answers(db):
    assert "hôm qua" in erp_cafe.answer("doanh thu hôm qua", TODAY)
    assert "Món bán chạy" in erp_cafe.answer("món nào bán chạy tuần này", TODAY)
    assert "Cần mua" in erp_cafe.answer("cần mua gì", TODAY)
    assert "Tồn kho" in erp_cafe.answer("tồn kho", TODAY)
    assert erp_cafe.answer("chào bạn", TODAY) is None


def test_database_is_read_only(db):
    with erp_cafe._connect() as conn, pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM orders")


def test_daily_report(db):
    text = erp_cafe.daily_report_text(TODAY)
    assert text.startswith("📋 BÁO CÁO NGÀY 10/12/2026") and "Doanh thu: 80.000đ" in text
