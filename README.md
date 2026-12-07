# Bot Telegram trợ lý công việc (AI)

Bot Telegram chạy 24/7, trả lời bằng AI (ChatGPT hoặc Claude), mặc định nói tiếng Việt với chế độ **💼 Trợ lý công việc**.

Dựa trên mã nguồn mở [father-bot/chatgpt_telegram_bot](https://github.com/father-bot/chatgpt_telegram_bot) (giấy phép MIT, xem `LICENSE`). README gốc tiếng Anh ở `README.upstream.md`.

## Những gì đã chỉnh so với bản gốc

- Thêm chế độ **💼 Trợ lý công việc** (trả lời tiếng Việt), đặt làm mặc định.
- Đọc cấu hình từ **biến môi trường**, nên deploy lên Railway/Render không cần sửa file và không lộ khoá bí mật lên GitHub.
- Chạy được chỉ với khoá OpenRouter (dùng Claude), không bắt buộc khoá OpenAI.
- `Dockerfile` tự chạy bot khi khởi động.

## Bạn cần chuẩn bị

1. **Token bot Telegram**: mở Telegram, nhắn **@BotFather**, gõ `/newbot`, đặt tên và username (kết thúc bằng `bot`). Bạn nhận được token dạng `123456789:AAF...`.
2. **Khoá AI** (chọn một hoặc cả hai, tính phí theo lượng dùng):
   - OpenAI (ChatGPT): https://platform.openai.com/api-keys
   - OpenRouter (dùng được Claude, GPT...): https://openrouter.ai/keys
3. **Username Telegram của bạn** (để chỉ mình bạn dùng được bot, tránh người lạ tiêu tiền API của bạn).

> Không bao giờ dán token hay khoá API vào code hoặc commit lên GitHub. Chỉ đặt chúng trong phần Variables của nơi deploy.

## Deploy 24/7 trên Railway (khuyên dùng)

1. Vào https://railway.com, đăng nhập bằng GitHub.
2. **New Project → Deploy from GitHub repo →** chọn repo này. Railway tự build bằng `Dockerfile`.
3. Trong cùng project bấm **+ New → Database → MongoDB** để tạo database.
4. Mở service của bot, tab **Variables**, thêm:

| Biến | Giá trị |
|---|---|
| `TELEGRAM_BOT_TOKEN` | token từ BotFather |
| `OPENAI_API_KEY` | khoá OpenAI (nếu có) |
| `OPENROUTER_API_KEY` | khoá OpenRouter (nếu có) |
| `MONGODB_URI` | `${{MongoDB.MONGO_URL}}` (tham chiếu tới database vừa tạo) |
| `ALLOWED_TELEGRAM_USERNAMES` | username của bạn, ví dụ `soi123` (nhiều người thì cách nhau bằng dấu phẩy) |

5. Railway tự khởi động lại. Mở Telegram, nhắn `/start` cho bot.

Railway có gói dùng thử, sau đó khoảng 5 USD/tháng (xem giá mới nhất trên trang của họ). Chi phí AI tính riêng theo lượng dùng.

## Deploy trên Render (cách khác)

Tạo **Background Worker** từ repo này (Render nhận `Dockerfile`), thêm các biến như bảng trên. Database MongoDB miễn phí có thể lấy ở MongoDB Atlas (https://www.mongodb.com/atlas), dán chuỗi kết nối vào `MONGODB_URI`. Background Worker của Render là gói trả phí.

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
