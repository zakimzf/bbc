#!/usr/bin/env python3
"""
Standalone Telegram bot for testing /TA command
"""
import asyncio
import logging
import os
import yaml

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

from sender.TelegramSender import TelegramSender

async def run_bot_only():
    """Run only the Telegram bot for testing"""
    print("Starting Telegram bot only...")

    try:
        # Load config
        config_file = "config.yml"
        with open(config_file, "r", encoding="utf-8") as f:
            config = yaml.load(f, Loader=yaml.FullLoader)

        # Create telegram sender
        telegram = TelegramSender(
            token=config["telegramToken"],
            chat_id=config["telegramChatId"],
            alert_chat_id=config["telegramAlertChatId"] if "telegramAlertChatId" in config and config["telegramAlertChatId"] != 0 else config["telegramChatId"],
            bot_emoji=config["botEmoji"],
            top_emoji=config["topEmoji"],
            news_emoji=config["newsEmoji"],
        )

        print("✓ Telegram bot initialized")

        # Create and run application
        application = telegram.create_application()
        print("✓ Telegram application created")

        # Check handlers
        handlers = application.handlers
        print(f"✓ Registered {len(handlers[0])} command handlers")

        print("🤖 Bot is running! Send /TA <symbol> commands to test...")
        print("Press Ctrl+C to stop")

        # Run the bot
        await application.run_polling()

    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        print(f"Error running bot: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_bot_only())
