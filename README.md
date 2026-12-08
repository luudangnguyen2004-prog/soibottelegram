# Bot Telegram trợ lý chủ quán cà phê (AI + ERP Cà phê)

Bot Telegram chạy 24/7, trả lời bằng AI (mặc định dùng mô hình miễn phí; có thể đổi sang ChatGPT hoặc Claude), nói tiếng Việt với chế độ **💼 Trợ lý công việc**.

Dựa trên mã nguồn mở [father-bot/chatgpt_telegram_bot](https://github.com/father-bot/chatgpt_telegram_bot) (giấy phép MIT, xem `LICENSE`). README gốc tiếng Anh ở `README.upstream.md`.

## Những gì đã chỉnh so với bản gốc

- Thêm chế độ **💼 Trợ lý công việc** (trả lời tiếng Việt), đặt làm mặc định.
- Đọc cấu hình từ **biến môi trường**, nên deploy lên Railway/Render không cần sửa file và không lộ khoá bí mật lên GitHub.
- Mặc định dùng mô hình AI miễn phí qua OpenRouter, không bắt buộc khoá OpenAI.
- Không cần MongoDB: tự dùng database tạm trong bộ nhớ khi chưa cấu hình.
- `Dockerfile` tự chạy bot khi khởi động.

## Đọc số liệu ERP Cà phê (chạy trên máy quán)

Bot đọc thẳng file dữ liệu của ERP Cà phê (**chỉ đọc, không sửa gì**) để chủ quán hỏi qua Telegram:

- `/doanhthu` doanh thu, giá vốn, lãi gộp, tiền mặt/chuyển khoản hôm nay. Thêm `homqua`, `tuan`, `thang`, `thangtruoc`, ví dụ `/doanhthu thang`.
- `/monbanchay` món bán chạy tháng này (thêm `homnay`, `tuan`...).
- `/tonkho` tồn kho hiện tại, `/canmua` hàng dưới mức tối thiểu và số lượng cần mua.
- Hỏi tự nhiên: "Hôm nay lãi bao nhiêu?", "Tuần này món nào bán chạy?" (AI miễn phí trả lời dựa trên số liệu ERP).

Vì ERP Cà phê chạy trên máy quán, bot cũng chạy trên chính máy đó (miễn phí; máy tắt thì bot tạm ngừng trả lời).

### Cài đặt trên máy quán (Windows)

1. Cần Python 3.10+ (máy đã chạy được ERP Cà phê là có).
2. Tải repo này về: trên GitHub bấm **Code → Download ZIP**, giải nén (hoặc `git clone`).
3. Bấm đúp **`CHAY_BOT.bat`**. Lần đầu nó mở file `config\bot.env` để bạn điền:
   - `TELEGRAM_BOT_TOKEN`: token từ @BotFather
   - `OPENROUTER_API_KEY`: khoá miễn phí ở https://openrouter.ai/keys
   - `ALLOWED_TELEGRAM_USERNAMES`: username Telegram của chủ quán (bắt buộc, để người lạ không xem được số liệu)
   - `CAFE_DB`: để trống thì bot tự tìm file dữ liệu ERP (`%APPDATA%\ERPCaPhe\cafe.db` hoặc bản chạy thử `data\demo.db`)
4. Lưu file, bấm đúp `CHAY_BOT.bat` lần nữa. Giữ cửa sổ mở là bot chạy; bot lỗi sẽ tự chạy lại.

Muốn bot tự chạy khi bật máy: nhấn `Win + R`, gõ `shell:startup`, tạo lối tắt (shortcut) tới `CHAY_BOT.bat` trong thư mục vừa mở.

## Chạy trên mạng hoàn toàn miễn phí (không đọc ERP)

Cách này không tốn tiền và không cần thẻ ngân hàng:

- **AI miễn phí**: mô hình `:free` trên OpenRouter (mặc định là Gemma 4 của Google). Tài khoản chưa nạp tiền được khoảng **50 tin nhắn/ngày**, 20 tin/phút.
- **Database**: không cần. Bot tự dùng bộ nhớ tạm; lịch sử trò chuyện và cài đặt sẽ mất khi bot khởi động lại (thường không ảnh hưởng gì).
- **Máy chủ 24/7**: gói **Free của Railway** (5 USD tín dụng miễn phí mỗi tháng, không cần thẻ). Bot dùng rất ít tài nguyên nên nằm gọn trong hạn mức này.

### Bước 1: Lấy token bot Telegram

Mở Telegram, nhắn **@BotFather**, gõ `/newbot`, đặt tên và username (kết thúc bằng `bot`). Bạn nhận được token dạng `123456789:AAF...`.

### Bước 2: Lấy khoá OpenRouter miễn phí

1. Vào https://openrouter.ai, đăng ký (đăng nhập bằng Google cũng được).
2. Vào https://openrouter.ai/keys, bấm **Create Key**, copy khoá dạng `sk-or-...`.
3. Không cần nạp tiền.

### Bước 3: Đưa bot lên Railway

1. Vào https://railway.com, đăng nhập bằng GitHub.
2. **New Project → Deploy from GitHub repo →** chọn repo `soibottelegram`.
3. Mở service vừa tạo, tab **Variables**, thêm:

| Biến | Giá trị |
|---|---|
| `TELEGRAM_BOT_TOKEN` | token ở bước 1 |
| `OPENROUTER_API_KEY` | khoá ở bước 2 |
| `ALLOWED_TELEGRAM_USERNAMES` | username Telegram của bạn (không có @), để người lạ không dùng hết lượt miễn phí của bạn |

4. Railway tự build và chạy lại. Mở Telegram, nhắn `/start` cho bot.

Tài khoản Railway mới có 30 ngày dùng thử. Hết hạn thì vào trang **Plans** trong phần cài đặt tài khoản Railway, chọn **Free** rồi bấm Redeploy service là bot chạy tiếp miễn phí.

> Không bao giờ dán token hay khoá API vào code hoặc commit lên GitHub (repo này đang công khai). Chỉ đặt chúng trong Variables.

## Khi muốn mạnh hơn (tốn phí, tuỳ chọn)

- **AI tốt hơn**: nạp tiền OpenRouter rồi chọn Claude/GPT trong `/settings`, hoặc thêm `OPENAI_API_KEY`. Nạp từ 10 USD một lần thì giới hạn mô hình miễn phí cũng tăng lên 1.000 tin/ngày.
- **Lưu lịch sử lâu dài**: tạo database MongoDB miễn phí ở MongoDB Atlas (gói M0, https://www.mongodb.com/atlas), copy chuỗi kết nối vào biến `MONGODB_URI`.

## Chạy trên máy riêng (tuỳ chọn)

```bash
cp config/config.example.yml config/config.yml   # điền token và khoá vào đây
cp config/config.example.env config/config.env
docker compose up --build -d
```

## Các lệnh của bot

- `/new` bắt đầu cuộc trò chuyện mới
- `/mode` đổi chế độ (Trợ lý công việc, Lập trình, Gia sư tiếng Anh...)
- `/settings` chọn mô hình AI
- `/balance` xem đã tiêu bao nhiêu
- `/help` xem hướng dẫn

## Tuỳ chỉnh

- Sửa lời dặn cho AI hoặc thêm chế độ mới: `config/chat_modes.yml`
- Thêm/bớt mô hình AI: `config/models.yml` (mô hình đầu danh sách là mặc định)
