#!/usr/bin/env python3
"""
Test script for /TA command functionality
"""
import asyncio
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sender.TelegramSender import TelegramSender
from telegram import Update
from telegram.ext import ContextTypes

class MockMessage:
    def __init__(self, chat_id):
        self.chat = MockChat(chat_id)

    async def reply_text(self, text):
        print(f"Bot would reply: {text}")

class MockChat:
    def __init__(self, chat_id):
        self.id = chat_id

class MockUpdate:
    def __init__(self, chat_id, message_text):
        self.effective_chat = MockChat(chat_id)
        self.message = MockMessage(chat_id)
        self.message.text = message_text

async def test_ta_command():
    """Test the /TA command handler directly"""
    print("Testing /TA command handler...")

    try:
        # Create TelegramSender instance
        telegram = TelegramSender(
            token='6134324860:AAG3yrWzx9NhOuPx_7D4mdRZ5EzyokM8KXs',
            chat_id=1146471541,
            alert_chat_id=0,
            bot_emoji='🤖',
            top_emoji='🏆',
            news_emoji='📰'
        )

        print("✓ TelegramSender created")

        # Create mock update for /TA BTCUSDT command
        update = MockUpdate(1146471541, "/TA BTCUSDT")

        # Create mock context with args
        class MockContext:
            def __init__(self):
                self.args = ["BTCUSDT"]

        context = MockContext()

        print("✓ Mock update and context created")

        # Call the handler directly
        print("Calling handle_ta_command...")
        await telegram.handle_ta_command(update, context)

        print("✓ /TA command handler executed successfully")

    except Exception as e:
        print(f"✗ Error testing /TA command: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ta_command())
