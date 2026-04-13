import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


def main() -> None:
    if not settings.bot_token:
        log.error("Укажите BOT_TOKEN в .env")
        sys.exit(1)

    bot = Bot(
        settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        url = settings.web_app_url.rstrip("/")
        kb = InlineKeyboardBuilder()
        kb.button(text="Открыть регистрацию", web_app=WebAppInfo(url=url))
        await message.answer(
            "Привет! Нажми кнопку ниже, чтобы открыть мини-приложение и "
            "зарегистрироваться на мероприятия.",
            reply_markup=kb.as_markup(),
        )

    @dp.message(F.web_app_data)
    async def web_app_data(message: Message) -> None:
        # Опционально: обработка данных с кнопки sendData
        await message.answer("Данные получены, спасибо!")

    async def runner() -> None:
        await dp.start_polling(bot)

    asyncio.run(runner())


if __name__ == "__main__":
    main()
