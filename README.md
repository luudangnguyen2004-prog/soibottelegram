# Bot Telegram báo cáo ERP Cà phê

Bot Telegram giúp chủ quán xem báo cáo công việc từ phần mềm **ERP Cà phê**: doanh thu, lãi, món bán chạy, tồn kho, hàng cần mua, và tự gửi báo cáo mỗi tối.

- **Không dùng AI**, không cần khoá API, **hoàn toàn miễn phí**.
- **Chỉ đọc** file dữ liệu ERP, không sửa gì.
- Chỉ trả lời những username Telegram được cho phép.

## Các lệnh

| Lệnh | Tác dụng |
|---|---|
| `/baocao` | Báo cáo hôm nay: doanh thu, 5 món bán chạy, hàng cần mua |
| `/doanhthu` | Số đơn, doanh thu, giá vốn, lãi gộp, tiền mặt/chuyển khoản. Thêm `homqua`, `tuan`, `tuantruoc`, `thang`, `thangtruoc` |
| `/monbanchay` | Món bán chạy (mặc định tháng này) |
| `/tonkho` | Tồn kho hiện tại và tổng giá trị kho |
| `/canmua` | Hàng dưới mức tồn tối thiểu và số lượng cần mua |
| `/nhanbaocao` | Bật/tắt báo cáo tự gửi mỗi tối (mặc định 22:00) |

Có thể nhắn ngắn thay cho lệnh: "doanh thu hôm qua", "món bán chạy tuần này", "tồn kho", "cần mua gì". Bot nhận theo từ khoá, không dùng AI.

## Cài trên máy quán (Windows)

Bot chạy trên cùng máy với ERP Cà phê vì dữ liệu ERP nằm trong file trên máy đó. Máy tắt thì bot tạm ngừng.

1. **Tạo bot**: mở Telegram, nhắn **@BotFather**, gõ `/newbot`, đặt tên và username (kết thúc bằng `bot`). Lưu lại token dạng `123456789:AAF...`.
2. **Tải code**: trên trang GitHub này bấm **Code → Download ZIP**, giải nén ra máy quán.
3. Bấm đúp **`CHAY_BOT.bat`**. Lần đầu nó mở file `config\bot.env`, điền:
   - `TELEGRAM_BOT_TOKEN`: token ở bước 1
   - `ALLOWED_TELEGRAM_USERNAMES`: username Telegram của chủ quán (không có @)
   - `CAFE_DB`: để trống thì bot tự tìm (`%APPDATA%\ERPCaPhe\cafe.db`, hoặc bản chạy thử `D:\Ai project\ERP Cà phê\data\demo.db`)
   - `BAO_CAO_LUC`: giờ tự gửi báo cáo, ví dụ `22:00`
4. Lưu file, bấm đúp `CHAY_BOT.bat` lần nữa. Giữ cửa sổ mở là bot chạy; bot lỗi sẽ tự chạy lại sau 10 giây.
5. Mở Telegram, nhắn `/start` cho bot, rồi `/nhanbaocao` để nhận báo cáo mỗi tối.

Muốn bot tự chạy khi bật máy: nhấn `Win + R`, gõ `shell:startup`, tạo lối tắt (shortcut) tới `CHAY_BOT.bat` trong thư mục vừa mở.

> Không đưa `config\bot.env` lên GitHub (đã có trong `.gitignore`), vì trong đó có token bot.

## Cấu trúc

- `bot/bot.py`: lệnh Telegram, kiểm tra quyền, báo cáo tự gửi.
- `bot/erp_cafe.py`: đọc dữ liệu ERP (chế độ chỉ đọc). Câu SQL giống `backend/reports/service.py` của ERP Cà phê: chỉ tính đơn đã bán, bỏ đơn huỷ.
- `tests/`: test trên database mẫu. Chạy: `python -m pytest -q tests`.

Nếu ERP Cà phê đổi cấu trúc bảng (`orders`, `order_lines`, `items`, `item_balances`, `stock_moves`), cần sửa `bot/erp_cafe.py` theo.
