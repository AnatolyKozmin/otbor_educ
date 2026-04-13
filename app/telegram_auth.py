import hashlib
import hmac
import json
from urllib.parse import parse_qsl

from app.config import settings


def validate_telegram_web_app_data(init_data: str) -> dict | None:
    """
    Проверка подписи Telegram Web App initData.
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if settings.skip_telegram_auth:
        if not (init_data or "").strip():
            return {
                "id": 999001,
                "first_name": "Разработчик",
                "username": "dev",
            }
        parsed = dict(parse_qsl(init_data, keep_blank_values=True))
        user_raw = parsed.get("user")
        if user_raw:
            try:
                return json.loads(user_raw)
            except json.JSONDecodeError:
                return None
        return {"id": 999001, "first_name": "Разработчик", "username": "dev"}

    if not settings.bot_token:
        return None

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    check_hash = parsed.pop("hash", None)
    if not check_hash:
        return None

    data_check_arr = [f"{k}={v}" for k, v in sorted(parsed.items())]
    data_check_string = "\n".join(data_check_arr)

    secret_key = hmac.new(
        b"WebAppData",
        settings.bot_token.encode(),
        hashlib.sha256,
    ).digest()

    computed = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(computed, check_hash):
        return None

    user_raw = parsed.get("user")
    if not user_raw:
        return None
    try:
        return json.loads(user_raw)
    except json.JSONDecodeError:
        return None
