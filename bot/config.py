import yaml
import dotenv
from pathlib import Path

config_dir = Path(__file__).parent.parent.resolve() / "config"

import os

# load yaml config (config.yml if present, else the example with defaults)
_yml = config_dir / "config.yml"
if not _yml.exists():
    _yml = config_dir / "config.example.yml"
with open(_yml, 'r') as f:
    config_yaml = yaml.safe_load(f)

# load .env config (optional)
_env = config_dir / "config.env"
config_env = dotenv.dotenv_values(_env) if _env.exists() else {}

# config/bot.env (chạy trên máy quán, không đưa lên GitHub): nạp vào biến môi trường nếu có
_bot_env = config_dir / "bot.env"
if _bot_env.exists():
    for _k, _v in dotenv.dotenv_values(_bot_env).items():
        if _v and not os.environ.get(_k):
            os.environ[_k] = _v

# environment variables override the files (used on Railway/Render, keeps secrets out of git)
_ENV_KEYS = {
    "TELEGRAM_BOT_TOKEN": "telegram_token",
    "OPENAI_API_KEY": "openai_api_key",
    "OPENAI_API_BASE": "openai_api_base",
    "OPENROUTER_API_KEY": "openrouter_api_key",
}
for _env_name, _key in _ENV_KEYS.items():
    if os.environ.get(_env_name):
        config_yaml[_key] = os.environ[_env_name]
if os.environ.get("ALLOWED_TELEGRAM_USERNAMES"):
    config_yaml["allowed_telegram_usernames"] = [
        int(x) if x.lstrip("-").isdigit() else x
        for x in (v.strip() for v in os.environ["ALLOWED_TELEGRAM_USERNAMES"].split(","))
        if x
    ]

# config parameters
telegram_token = config_yaml["telegram_token"]
openai_api_key = config_yaml.get("openai_api_key") or None
openai_api_base = config_yaml.get("openai_api_base", None)
openrouter_api_key = config_yaml.get("openrouter_api_key", None)
openrouter_api_base = config_yaml.get("openrouter_api_base", "https://openrouter.ai/api/v1")
allowed_telegram_usernames = config_yaml["allowed_telegram_usernames"]
new_dialog_timeout = config_yaml["new_dialog_timeout"]
enable_message_streaming = config_yaml.get("enable_message_streaming", True)
return_n_generated_images = config_yaml.get("return_n_generated_images", 1)
image_size = config_yaml.get("image_size", "1024x1024")
n_chat_modes_per_page = config_yaml.get("n_chat_modes_per_page", 5)
# MongoDB: an env var wins; docker-compose (config/config.env present) uses its local mongo;
# otherwise None = in-memory database (free, nothing to set up, history resets on restart)
mongodb_uri = (
    os.environ.get("MONGODB_URI")
    or os.environ.get("MONGO_URL")  # Railway's MongoDB plugin exposes this name
    or (f"mongodb://mongo:{config_env.get('MONGODB_PORT', 27017)}" if config_env else None)
)

# chat_modes
with open(config_dir / "chat_modes.yml", 'r') as f:
    chat_modes = yaml.safe_load(f)

# models
with open(config_dir / "models.yml", 'r') as f:
    models = yaml.safe_load(f)

# offer only models whose provider has a key (the first one left is the default)
def _has_key(m):
    provider = models["info"][m].get("provider", "openai")
    return bool(openrouter_api_key) if provider == "openrouter" else bool(openai_api_key)

if openai_api_key or openrouter_api_key:
    models["available_text_models"] = [m for m in models["available_text_models"] if _has_key(m)]

# files
help_group_chat_video_path = Path(__file__).parent.parent.resolve() / "static" / "help_group_chat.mp4"
