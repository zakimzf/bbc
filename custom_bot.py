#!/usr/bin/env python3
"""
Custom Telegram bot using direct Bot API calls
"""
import asyncio
import json
import logging
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sender.TelegramSender import TelegramSender

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

class CustomTelegramBot:
    def __init__(self, token, chat_id):
        self.token = token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.last_update_id = 0

        # Create telegram sender for analysis
        self.telegram_sender = TelegramSender(
            token=token,
            chat_id=chat_id,
            alert_chat_id=0,
            bot_emoji='🤖',
            top_emoji='🏆',
            news_emoji='📰'
        )

    async def get_updates(self):
        """Get updates from Telegram"""
        import aiohttp

        url = f"{self.base_url}/getUpdates"
        params = {
            'offset': self.last_update_id + 1,
            'timeout': 30
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('result', [])
                    else:
                        print(f"Error getting updates: {response.status}")
                        return []
            except Exception as e:
                print(f"Error in get_updates: {e}")
                return []

    async def send_message(self, chat_id, text):
        """Send message to Telegram"""
        import aiohttp

        url = f"{self.base_url}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'Markdown'
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, data=data) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        print(f"Error sending message: {response.status}")
                        return None
            except Exception as e:
                print(f"Error sending message: {e}")
                return None

    async def handle_ta_command(self, chat_id, symbol):
        """Handle /TA command"""
        try:
            print(f"Processing /TA command for {symbol} in chat {chat_id}")

            # Check authorization
            if chat_id not in [self.chat_id]:
                await self.send_message(chat_id, "❌ Unauthorized")
                return

            # Send processing message
            await self.send_message(chat_id, f"🔍 Analyzing {symbol}...")

            # Perform analysis
            chart_path, analysis = self.telegram_sender.ta_analyzer.analyze_asset(symbol)

            if chart_path and analysis:
                # Send analysis text
                await self.send_message(chat_id, analysis)

                # Send chart using telegram sender
                await self.telegram_sender.send_photo(chart_path, f"📈 {symbol} Technical Chart", False)
                print(f"✓ Analysis sent for {symbol}")
            else:
                await self.send_message(chat_id, f"❌ Failed to analyze {symbol}. {analysis}")
                print(f"✗ Analysis failed for {symbol}")

        except Exception as e:
            print(f"Error in TA command: {e}")
            await self.send_message(chat_id, "❌ Error processing TA command")

    async def process_update(self, update):
        """Process a single update"""
        try:
            message = update.get('message', {})
            if not message:
                return

            chat_id = message['chat']['id']
            text = message.get('text', '')

            if text.startswith('/TA ') or text.startswith('/ta '):
                # Extract symbol
                parts = text.split()
                if len(parts) == 2:
                    symbol = parts[1].upper()
                    await self.handle_ta_command(chat_id, symbol)
                else:
                    await self.send_message(chat_id, "Usage: /TA <ASSET_SYMBOL>\nExample: /TA BTCUSDT")
            elif text in ['/TA', '/ta']:
                await self.send_message(chat_id, "Usage: /TA <ASSET_SYMBOL>\nExample: /TA BTCUSDT")

        except Exception as e:
            print(f"Error processing update: {e}")

    async def run(self):
        """Run the bot"""
        print("🤖 Custom Telegram bot started!")
        print("Send /TA <symbol> commands to test...")

        while True:
            try:
                # Get updates
                updates = await self.get_updates()

                for update in updates:
                    self.last_update_id = max(self.last_update_id, update['update_id'])
                    await self.process_update(update)

                # Small delay to avoid hammering the API
                await asyncio.sleep(1)

            except KeyboardInterrupt:
                print("\nBot stopped by user")
                break
            except Exception as e:
                print(f"Error in main loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying

async def main():
    """Main function"""
    # Use the same token and chat ID
    bot = CustomTelegramBot(
        token='6134324860:AAG3yrWzx9NhOuPx_7D4mdRZ5EzyokM8KXs',
        chat_id=1146471541
    )

    await bot.run()

if __name__ == "__main__":
    # Install aiohttp if needed
    try:
        import aiohttp
    except ImportError:
        print("Installing aiohttp...")
        os.system("pip install aiohttp")

    asyncio.run(main())
