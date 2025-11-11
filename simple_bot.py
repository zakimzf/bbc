#!/usr/bin/env python3
"""
Simple standalone Telegram bot for /TA command testing
"""
import os
# Set timezone before any imports
os.environ['TZ'] = 'UTC'

import asyncio
import logging
import sys

# Monkey patch APScheduler timezone issue
import apscheduler.util
original_astimezone = apscheduler.util.astimezone
def patched_astimezone(tz):
    if tz is None:
        import pytz
        return pytz.UTC
    return original_astimezone(tz)
apscheduler.util.astimezone = patched_astimezone

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from sender.TelegramSender import TelegramSender

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def main():
    """Run the Telegram bot"""
    print("Starting simple Telegram bot...")

    # Create telegram sender
    telegram = TelegramSender(
        token='6134324860:AAG3yrWzx9NhOuPx_7D4mdRZ5EzyokM8KXs',
        chat_id=1146471541,
        alert_chat_id=0,
        bot_emoji='🤖',
        top_emoji='🏆',
        news_emoji='📰'
    )

    print("✓ Telegram sender created")

    # Create application directly
    application = Application.builder().token(telegram.token).build()

    # Add command handlers manually
    async def ta_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /TA command"""
        try:
            print(f"Received /TA command from chat {update.effective_chat.id}")

            # Check authorization
            if update.effective_chat.id not in [telegram.chat_id, telegram.alert_chat_id]:
                await update.message.reply_text("❌ Unauthorized")
                return

            # Get symbol
            if not context.args or len(context.args) != 1:
                await update.message.reply_text("Usage: /TA <ASSET_SYMBOL>\nExample: /TA BTCUSDT")
                return

            symbol = context.args[0].upper()
            print(f"Analyzing {symbol}...")

            # Send processing message
            await update.message.reply_text(f"🔍 Analyzing {symbol}...")

            # Perform analysis
            chart_path, analysis = telegram.ta_analyzer.analyze_asset(symbol)

            if chart_path and analysis:
                # Send analysis
                await update.message.reply_text(analysis)

                # Send chart
                await telegram.send_photo(chart_path, f"📈 {symbol} Technical Chart")
                print(f"✓ Analysis sent for {symbol}")
            else:
                await update.message.reply_text(f"❌ Failed to analyze {symbol}. {analysis}")
                print(f"✗ Analysis failed for {symbol}")

        except Exception as e:
            print(f"Error in TA command: {e}")
            await update.message.reply_text("❌ Error processing TA command")

    # Add handlers
    application.add_handler(CommandHandler("ta", ta_command))
    application.add_handler(CommandHandler("TA", ta_command))

    print("✓ Command handlers registered")
    print("🤖 Bot is running! Send /TA <symbol> commands...")
    print("Press Ctrl+C to stop")

    try:
        # Run the bot
        await application.run_polling()
    except KeyboardInterrupt:
        print("\nBot stopped")
    except Exception as e:
        print(f"Bot error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
