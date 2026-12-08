"""Đọc số liệu ERP Cà phê (SQLite) cho chủ quán. CHỈ ĐỌC: mở file ở chế độ read-only, không ghi gì.

Câu SQL giữ giống backend/reports/service.py của ERP Cà phê: chỉ tính đơn 'da_ban' (bỏ đơn huỷ),
số lượng kho lưu theo phần nghìn (qty_milli), tiền là số nguyên VND, created_at là giờ địa phương của quán.
Đường dẫn file lấy từ biến môi trường CAFE_DB (giống ERP).
"""
import os
import sqlite3
from datetime import date, timedelta
from pathlib import Path


def db_path():
    value = os.environ.get("CAFE_DB", "").strip()
    return Path(value).expanduser() if value else None


def enabled() -> bool:
    return db_path() is not None


def _connect() -> sqlite3.Connection:
    path = db_path()
    if path is None:
        raise RuntimeError("Chưa cấu hình CAFE_DB (đường dẫn file dữ liệu ERP Cà phê).")
    if not path.is_file():
        raise RuntimeError(f"Không thấy file dữ liệu ERP: {path}")
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


# ---------- khoảng thời gian ----------
import unicodedata


def plain(text: str) -> str:
    """Bỏ dấu, chữ thường, bỏ khoảng trắng: 'Tuần trước' -> 'tuantruoc'."""
    text = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return "".join(c for c in text if c.isalnum() and unicodedata.category(c) != "Mn")


def period(arg: str = "", today: date = None, default: str = "homnay"):
    """Trả về (start, end, nhãn) từ chữ như 'homqua', 'tuần này', 'tháng trước'. Không hiểu thì dùng mặc định."""
    today = today or date.today()
    key = plain(arg) or default
    monday = today - timedelta(days=today.weekday())
    if "homqua" in key or key == "hq":
        d = today - timedelta(days=1)
        return d, d, "hôm qua"
    if "tuantruoc" in key:
        return monday - timedelta(days=7), monday - timedelta(days=1), "tuần trước"
    if "7ngay" in key:
        return today - timedelta(days=6), today, "7 ngày qua"
    if "tuan" in key:
        return monday, today, "tuần này"
    if "thangtruoc" in key:
        last = today.replace(day=1) - timedelta(days=1)
        return last.replace(day=1), last, "tháng trước"
    if "thang" in key:
        return today.replace(day=1), today, "tháng này"
    if "homnay" in key or key == "hn":
        return today, today, "hôm nay"
    return period(default, today) if key != default else (today, today, "hôm nay")


# ---------- truy vấn (giống reports/service.py) ----------
def revenue(conn, start: date, end: date) -> dict:
    r = conn.execute(
        """SELECT COUNT(*) AS orders, COALESCE(SUM(subtotal),0) AS subtotal, COALESCE(SUM(discount),0) AS discount,
                  COALESCE(SUM(total),0) AS total, COALESCE(SUM(cost),0) AS cost,
                  COALESCE(SUM(CASE payment WHEN 'tien_mat' THEN total ELSE 0 END),0) AS cash,
                  COALESCE(SUM(CASE payment WHEN 'chuyen_khoan' THEN total ELSE 0 END),0) AS bank
           FROM orders WHERE status = 'da_ban' AND substr(created_at, 1, 10) BETWEEN ? AND ?""",
        (start.isoformat(), end.isoformat())).fetchone()
    price_gap = conn.execute(
        "SELECT COALESCE(SUM(-value),0) FROM stock_moves WHERE kind = 'chenh_gia' AND substr(at, 1, 10) BETWEEN ? AND ?",
        (start.isoformat(), end.isoformat())).fetchone()[0]
    d = dict(r)
    d["profit"] = d["total"] - d["cost"]
    d["price_gap"] = price_gap
    return d


def products(conn, start: date, end: date, limit: int = 10) -> list:
    return [dict(r) for r in conn.execute(
        """SELECT l.product_name || CASE l.size WHEN '' THEN '' ELSE ' (' || l.size || ')' END AS product,
                  SUM(l.qty) AS qty, SUM(l.amount) AS amount, SUM(l.amount) - SUM(l.cost) AS profit
           FROM order_lines l JOIN orders o ON o.id = l.order_id
           WHERE o.status = 'da_ban' AND substr(o.created_at, 1, 10) BETWEEN ? AND ?
           GROUP BY l.size_id, l.product_name, l.size ORDER BY qty DESC, product LIMIT ?""",
        (start.isoformat(), end.isoformat(), limit))]


def stock(conn) -> list:
    rows = conn.execute(
        """SELECT i.name, i.base_unit, i.buy_unit, i.buy_factor_milli, i.min_qty_milli,
                  COALESCE(b.qty_milli, 0) AS qty_milli, COALESCE(b.value, 0) AS value
           FROM items i LEFT JOIN item_balances b ON b.item_id = i.id
           WHERE (i.active = 1 OR COALESCE(b.qty_milli, 0) <> 0) ORDER BY i.kind DESC, i.name""").fetchall()
    result = []
    for r in rows:
        low = r["qty_milli"] < 0 or r["qty_milli"] < r["min_qty_milli"]
        lack = r["min_qty_milli"] - r["qty_milli"] if low else 0
        packs = -(-lack // r["buy_factor_milli"])
        result.append({"name": r["name"], "qty": r["qty_milli"] / 1000, "unit": r["base_unit"],
                       "min": r["min_qty_milli"] / 1000, "value": r["value"], "low": low,
                       "buy": f"{packs} {r['buy_unit']}" if packs else ""})
    return result


# ---------- định dạng tin nhắn ----------
def money(v) -> str:
    return f"{int(v):,}".replace(",", ".") + "đ"


def qty(v) -> str:
    return (f"{v:,.3f}".rstrip("0").rstrip(".")).replace(",", "X").replace(".", ",").replace("X", ".")


def _range(start, end) -> str:
    return f"{start:%d/%m}" if start == end else f"{start:%d/%m} - {end:%d/%m}"


def revenue_text(arg: str = "", today: date = None) -> str:
    start, end, label = period(arg, today)
    with _connect() as conn:
        r = revenue(conn, start, end)
    lines = [f"💰 Doanh thu {label} ({_range(start, end)})",
             f"• Số đơn: {r['orders']}",
             f"• Doanh thu: {money(r['total'])}" + (f" (đã giảm giá {money(r['discount'])})" if r["discount"] else ""),
             f"• Giá vốn: {money(r['cost'])}",
             f"• Lãi gộp: {money(r['profit'])}",
             f"• Tiền mặt: {money(r['cash'])} | Chuyển khoản: {money(r['bank'])}"]
    if r["price_gap"]:
        lines.append(f"• Chênh giá do bán âm kho: {money(r['price_gap'])}")
    return "\n".join(lines)


def products_text(arg: str = "", today: date = None, limit: int = 10) -> str:
    start, end, label = period(arg, today, default="thang")
    with _connect() as conn:
        rows = products(conn, start, end, limit)
    if not rows:
        return f"Chưa bán món nào {label}."
    lines = [f"🏆 Món bán chạy {label} ({_range(start, end)})"]
    lines += [f"{i}. {r['product']}: {r['qty']} ly, {money(r['amount'])}, lãi {money(r['profit'])}" for i, r in enumerate(rows, 1)]
    return "\n".join(lines)


def stock_text(only_low: bool = False) -> str:
    with _connect() as conn:
        rows = stock(conn)
    if only_low:
        rows = [r for r in rows if r["low"]]
        if not rows:
            return "✅ Không có mặt hàng nào dưới mức tồn tối thiểu."
        lines = ["🛒 Cần mua (dưới mức tồn tối thiểu)"]
        lines += [f"• {r['name']}: còn {qty(r['qty'])} {r['unit']} (tối thiểu {qty(r['min'])}) → mua ít nhất {r['buy']}" for r in rows]
        return "\n".join(lines)
    lines = ["📦 Tồn kho hiện tại"]
    lines += [f"{'⚠️' if r['low'] else '•'} {r['name']}: {qty(r['qty'])} {r['unit']}" for r in rows]
    lines.append(f"Tổng giá trị kho: {money(sum(r['value'] for r in rows))}")
    return "\n".join(lines)


def daily_report_text(today: date = None) -> str:
    """Báo cáo cuối ngày: doanh thu hôm nay, 5 món bán chạy hôm nay, hàng cần mua."""
    today = today or date.today()
    return "\n\n".join([f"📋 BÁO CÁO NGÀY {today:%d/%m/%Y}", revenue_text("homnay", today),
                         products_text("homnay", today, limit=5), stock_text(only_low=True)])


def answer(text: str, today: date = None):
    """Hiểu câu hỏi đơn giản bằng từ khoá (không dùng AI). Trả về câu trả lời hoặc None nếu không hiểu."""
    key = plain(text)
    if any(w in key for w in ("canmua", "hethang", "sapehet", "saphet", "nhaphang")):
        return stock_text(only_low=True)
    if any(w in key for w in ("tonkho", "kho", "conbaonhieu")):
        return stock_text()
    if any(w in key for w in ("banchay", "monnao", "chaynhat", "bannhieu")):
        return products_text(text, today)
    if any(w in key for w in ("baocao", "tongket")):
        return daily_report_text(today)
    if any(w in key for w in ("doanhthu", "lai", "banduoc", "thu", "tien", "don")):
        return revenue_text(text, today)
    return None
