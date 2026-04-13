from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    bot_token: str = ""
    # Публичный HTTPS URL мини-приложения (без завершающего слэша)
    web_app_url: str = "https://example.com"
    database_path: str = "./data/app.db"
    # Для локальной разработки можно отключить проверку подписи (только dev!)
    skip_telegram_auth: bool = False


settings = Settings()
