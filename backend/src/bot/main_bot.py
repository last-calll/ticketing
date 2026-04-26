import asyncio
import os
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
from src.bot.handlers import router
from aiogram.types import BotCommand

load_dotenv()

async def main():
    bot = Bot(token=os.getenv("TELEGRAM_TOKEN"))
    dp = Dispatcher()
    
    # Register handlers
    dp.include_router(router)
    
    print("Bot is polling...")
    await bot.set_my_commands([
        BotCommand(command="start", description="Main Menu"),
        BotCommand(command="create", description="Create a New Ticket")
    ])
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())