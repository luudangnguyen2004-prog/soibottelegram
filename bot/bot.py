"""Bot Telegram báo cáo công việc cho chủ quán từ ERP Cà phê. Không dùng AI, không cần khoá API.

Cấu hình bằng biến môi trường hoặc file config/bot.env (xem config/bot.env.example).
"""
import json
import logging
import os
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo

import dotenv
from telegram import BotCommand, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

import erp_cafe

ROOT = Path(__file__).resolve().parent.parent
# giá trị đã điền trong config/bot.env được ưu tiên; ô để trống thì dùng giá trị CHAY_BOT.bat tự tìm
for _key, _value in dotenv.dotenv_values(ROOT / "config" / "bot.env").items():
    if _value and _value.strip():
        os.environ[_key] = _value.strip()

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("bot")

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TZ = ZoneInfo(os.environ.get("TIMEZONE", "Asia/Ho_Chi_Minh"))
REPORT_TIME = os.environ.get("BAO_CAO_LUC", "22:00").strip()  # để trống = không tự gửi
SUBSCRIBERS_FILE = ROOT / "config" / "nguoi_nhan_bao_cao.json"


def _allowed() -> tuple[set, set]:
    names, ids = set(), set()
    for x in os.environ.get("ALLOWED_TELEGRAM_USERNAMES", "").split(","):
        x = x.strip().lstrip("@")
        if x.lstrip("-").isdigit():
            ids.add(int(x))
        elif x:
            names.add(x.lower())
    return names, ids


ALLOWED_NAMES, ALLOWED_IDS = _allowed()


def is_allowed(update: Update) -> bool:
    user = update.effective_user
    if user is None:
        return False
    return user.id in ALLOWED_IDS or (user.username or "").lower() in ALLOWED_NAMES


# ---------- người nhận báo cáo tự động ----------
def load_subscribers() -> set:
    try:
        return set(json.loads(SUBSCRIBERS_FILE.read_text(encoding="utf-8")))
    except (FileNotFoundError, ValueError):
        return set()


def save_subscribers(chat_ids: set) -> None:
    SUBSCRIBERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SUBSCRIBERS_FILE.write_text(json.dumps(sorted(chat_ids)), encoding="utf-8")


# ---------- lệnh ----------
HELP = (
    "📊 Bot báo cáo ERP Cà phê\n\n"
    "/baocao – Báo cáo hôm nay (doanh thu, món bán chạy, hàng cần mua)\n"
    "/doanhthu – Doanh thu, lãi gộp. Thêm: homqua, tuan, tuantruoc, thang, thangtruoc\n"
    "   ví dụ: /doanhthu thang\n"
    "/monbanchay – Món bán chạy tháng này (thêm: homnay, tuan...)\n"
    "/tonkho – Tồn kho hiện tại\n"
    "/canmua – Hàng dưới mức tồn tối thiểu\n"
    "/nhanbaocao – Bật/tắt báo cáo tự gửi mỗi tối\n\n"
    "Hoặc nhắn ngắn: \"doanh thu hôm qua\", \"món bán chạy tuần này\", \"tồn kho\", \"cần mua gì\"."
)


async def reply(update: Update, build) -> None:
    if not is_allowed(update):
        user = update.effective_user
        await update.message.reply_text(
            "Bạn chưa có quyền xem số liệu quán.\n"
            f"Nhờ chủ quán thêm username @{user.username} hoặc ID {user.id} vào ALLOWED_TELEGRAM_USERNAMES.")
        return
    try:
        text = build()
    except Exception as e:
        log.exception("Lỗi đọc ERP")
        text = f"⚠️ Không đọc được dữ liệu ERP: {e}"
    await update.message.reply_text(text or "Mình chưa hiểu. Gõ /help để xem các lệnh.")


def args(context: ContextTypes.DEFAULT_TYPE) -> str:
    return " ".join(context.args or [])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, lambda: HELP)


async def daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, erp_cafe.daily_report_text)


async def revenue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, lambda: erp_cafe.revenue_text(args(context)))


async def products(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, lambda: erp_cafe.products_text(args(context)))


async def stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, erp_cafe.stock_text)


async def to_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, lambda: erp_cafe.stock_text(only_low=True))


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply(update, lambda: erp_cafe.answer(update.message.text))


async def toggle_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    def build():
        chat_ids = load_subscribers()
        chat_id = update.effective_chat.id
        if chat_id in chat_ids:
            chat_ids.discard(chat_id)
            save_subscribers(chat_ids)
            return "🔕 Đã tắt báo cáo tự gửi."
        chat_ids.add(chat_id)
        save_subscribers(chat_ids)
        if not REPORT_TIME:
            return "Đã ghi nhận, nhưng BAO_CAO_LUC đang để trống nên bot chưa tự gửi."
        return f"🔔 Đã bật. Mỗi ngày lúc {REPORT_TIME} bot sẽ gửi báo cáo vào đây. Gõ /nhanbaocao lần nữa để tắt."
    await reply(update, build)


async def send_daily_reports(context: ContextTypes.DEFAULT_TYPE):
    try:
        text = erp_cafe.daily_report_text()
    except Exception as e:
        text = f"⚠️ Không đọc được dữ liệu ERP để gửi báo cáo: {e}"
    for chat_id in load_subscribers():
        try:
            await context.bot.send_message(chat_id, text)
        except Exception:
            log.exception("Không gửi được báo cáo tới %s", chat_id)


async def post_init(app: Application):
    await app.bot.set_my_commands([
        BotCommand("baocao", "Báo cáo hôm nay"),
        BotCommand("doanhthu", "Doanh thu (homqua, tuan, thang...)"),
        BotCommand("monbanchay", "Món bán chạy"),
        BotCommand("tonkho", "Tồn kho"),
        BotCommand("canmua", "Hàng cần mua"),
        BotCommand("nhanbaocao", "Bật/tắt báo cáo mỗi tối"),
        BotCommand("help", "Hướng dẫn"),
    ])


def main():
    if not TOKEN:
        raise SystemExit("Thiếu TELEGRAM_BOT_TOKEN (điền vào config/bot.env).")
    if not (ALLOWED_NAMES or ALLOWED_IDS):
        raise SystemExit("Thiếu ALLOWED_TELEGRAM_USERNAMES (username Telegram của chủ quán) trong config/bot.env.")
    if not erp_cafe.enabled():
        raise SystemExit("Thiếu CAFE_DB (đường dẫn file dữ liệu ERP Cà phê) trong config/bot.env.")
    log.info("Đọc ERP tại %s", erp_cafe.db_path())

    app = Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("baocao", daily))
    app.add_handler(CommandHandler("doanhthu", revenue))
    app.add_handler(CommandHandler("monbanchay", products))
    app.add_handler(CommandHandler("tonkho", stock))
    app.add_handler(CommandHandler("canmua", to_buy))
    app.add_handler(CommandHandler("nhanbaocao", toggle_subscription))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))

    if REPORT_TIME:
        hour, minute = (int(x) for x in REPORT_TIME.split(":"))
        app.job_queue.run_daily(send_daily_reports, time(hour, minute, tzinfo=TZ))
        log.info("Báo cáo tự gửi lúc %s mỗi ngày", REPORT_TIME)

    log.info("Bot đang chạy...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
