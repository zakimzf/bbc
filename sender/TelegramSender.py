import logging
import asyncio

from concurrent.futures import ThreadPoolExecutor
from telegram import Bot, Update
from telegram.constants import ParseMode
from telegram.error import RetryAfter
from telegram.ext import Application, CommandHandler, ContextTypes
from time import sleep
from utils.TechnicalAnalysis import TechnicalAnalysis


class TelegramSender:
    def __init__(
        self,
        token,
        chat_id,
        alert_chat_id=0,
        bot_emoji="\U0001F916",  # 🤖
        top_emoji="\U0001F3C6",  # 🏆
        news_emoji="\U0001F4F0",  # 📰
    ):

        self.token = token
        self.chat_id = chat_id
        self.alert_chat_id = alert_chat_id

        self.bot_emoji = bot_emoji
        self.top_emoji = top_emoji
        self.news_emoji = news_emoji

        self.bot = Bot(self.token)
        self.ta_analyzer = TechnicalAnalysis()

        self.logger = logging.getLogger("telegram-sender")

    def is_alert_chat_enabled(self):
        return self.alert_chat_id != 0 and self.alert_chat_id != self.chat_id

    async def send_message(self, message, is_alert_chat=False):
        chat_id = self.chat_id if not is_alert_chat else self.alert_chat_id

        self.logger.info(message)
        try:
            await self.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode=ParseMode.MARKDOWN,
                disable_web_page_preview=True,
            )
        except RetryAfter as e:
            self.logger.error(
                "Flood limit is exceeded. Sleep {} seconds.", e.retry_after
            )
            await asyncio.sleep(e.retry_after)
            # Resend message
            await self.send_message(message, is_alert_chat)
        except Exception as e:
            self.logger.error(str(e))

    async def send_generic_message(self, message, args=None, is_alert_chat=False):
        if args is not None:
            message = message.format(args)
        await self.send_message(self.bot_emoji + " " + message, is_alert_chat)

    async def send_report_message(self, message, args=None, is_alert_chat=False):
        if args is not None:
            message = message.format(args)
        await self.send_message(self.top_emoji + " " + message, is_alert_chat)

    async def send_news_message(self, message, args=None, is_alert_chat=False):
        if args is not None:
            message = message.format(args)
        await self.send_message(self.news_emoji + " " + message, is_alert_chat)

    async def send_photo(self, photo_path, caption=None, is_alert_chat=False):
        """Send photo with optional caption"""
        chat_id = self.chat_id if not is_alert_chat else self.alert_chat_id

        try:
            with open(photo_path, 'rb') as photo:
                await self.bot.send_photo(
                    chat_id=chat_id,
                    photo=photo,
                    caption=caption,
                    parse_mode=ParseMode.MARKDOWN if caption else None
                )
        except Exception as e:
            self.logger.error(f"Error sending photo: {e}")

    async def handle_ta_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /TA command"""
        try:
            # Check if user is authorized
            if update.effective_chat.id not in [self.chat_id, self.alert_chat_id]:
                return

            # Get asset symbol from command
            if not context.args or len(context.args) != 1:
                await update.message.reply_text("Usage: /TA <ASSET_SYMBOL>\nExample: /TA BTCUSDT")
                return

            symbol = context.args[0].upper()

            # Send processing message
            await update.message.reply_text(f"🔍 Analyzing {symbol}...")

            # Perform technical analysis
            chart_path, analysis = self.ta_analyzer.analyze_asset(symbol)

            if chart_path and analysis:
                # Send analysis text
                await update.message.reply_text(analysis)

                # Send chart
                await self.send_photo(chart_path, f"📈 {symbol} Technical Chart")
            else:
                await update.message.reply_text(f"❌ Failed to analyze {symbol}. {analysis}")

        except Exception as e:
            self.logger.error(f"Error handling TA command: {e}")
            await update.message.reply_text("❌ Error processing TA command")

    def create_application(self):
        """Create telegram application with command handlers"""
        from telegram.ext import Application

        # Create application using builder pattern
        application = Application.builder().token(self.token).build()

        # Add command handlers
        application.add_handler(CommandHandler("ta", self.handle_ta_command))
        application.add_handler(CommandHandler("TA", self.handle_ta_command))

        return application
