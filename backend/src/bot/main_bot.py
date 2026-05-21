import asyncio
import os
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv
from src.bot.handlers import router
from aiogram.types import BotCommand

load_dotenv()

async def main():
    bot = Bot(token=os.getenv("TELEGRAM_TOKEN"))
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Register handlers
    dp.include_router(router)
    
    print("Bot is polling...")
    await bot.set_my_commands([
        BotCommand(command="start", description="Main Menu")
    ])
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())