import colorlog, logging
import os
import yaml
import asyncio

# Monkey patch APScheduler timezone issue
import apscheduler.util
import pytz

original_astimezone = apscheduler.util.astimezone
def patched_astimezone(tz):
    if tz is None:
        return pytz.UTC
    try:
        return original_astimezone(tz)
    except TypeError:
        # If the original function fails, try to handle it with pytz
        if hasattr(tz, 'zone'):
            return pytz.timezone(tz.zone)
        return pytz.UTC
apscheduler.util.astimezone = patched_astimezone

from alerter import BinancePumpAndDumpAlerter
from reporter import ReportGenerator
from sender import TelegramSender
from utils import ConversionUtils

# Read config
__location__ = os.path.realpath(os.path.join(os.getcwd(), os.path.dirname(__file__)))
config_file = "config.yml"

# Using dev config while development
config_dev_file = "config.dev.yml"
if os.path.isfile(config_dev_file):
    config_file = config_dev_file

yaml_file = open(os.path.join(__location__, config_file), "r", encoding="utf-8")

config = yaml.load(yaml_file, Loader=yaml.FullLoader)

# Define the log format
bold_seq = "\033[1m"
log_format = "[%(asctime)s] %(processName)-12s %(threadName)-23s %(levelname)-8s %(name)-23s %(message)s"
color_format = f"{bold_seq} " "%(log_color)s " f"{log_format}"

colorlog.basicConfig(
    # Define logging level according to the configuration
    level=logging.DEBUG if config["debug"] is True else logging.INFO,
    # Declare the object we created to format the log messages
    format=color_format,
    # Declare handlers for the Console
    handlers=[logging.StreamHandler()],
)

# Define your logger name
logger = logging.getLogger("binance-pump-alerts-app")

# Logg whole configuration during the startup
logger.info("Using config file: %s", config_file)
logger.debug("Config: %s", config)


async def run_telegram_bot(telegram_sender):
    """Run the telegram bot with proper command handling"""
    import aiohttp

    base_url = f"https://api.telegram.org/bot{telegram_sender.token}"
    last_update_id = 0

    print("🤖 Telegram bot started!")

    while True:
        try:
            # Get updates
            url = f"{base_url}/getUpdates"
            params = {
                'offset': last_update_id + 1,
                'timeout': 30
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        updates = data.get('result', [])

                        for update in updates:
                            last_update_id = max(last_update_id, update['update_id'])

                            # Process message
                            message = update.get('message', {})
                            if not message:
                                continue

                            chat_id = message['chat']['id']
                            text = message.get('text', '')

                            # Check authorization
                            if chat_id not in [telegram_sender.chat_id, telegram_sender.alert_chat_id]:
                                continue

                            # Handle /TA command using TelegramSender's handler
                            if text.startswith('/TA ') or text.startswith('/ta ') or text == '/TA' or text == '/ta':
                                # Create mock update and context for the handler
                                class MockUpdate:
                                    def __init__(self, message, chat):
                                        self.effective_chat = chat
                                        self.message = message

                                class MockMessage:
                                    def __init__(self, chat_id, text):
                                        self.chat = MockChat(chat_id)
                                        self.text = text

                                    async def reply_text(self, text):
                                        send_url = f"{base_url}/sendMessage"
                                        send_data = {
                                            'chat_id': chat_id,
                                            'text': text,
                                            'parse_mode': 'Markdown'
                                        }
                                        async with aiohttp.ClientSession() as session:
                                            async with session.post(send_url, data=send_data) as send_response:
                                                pass

                                class MockChat:
                                    def __init__(self, chat_id):
                                        self.id = chat_id

                                class MockContext:
                                    def __init__(self, args):
                                        self.args = args

                                # Parse command
                                parts = text.split()
                                if len(parts) >= 2:
                                    symbol = parts[1].upper()
                                    context = MockContext([symbol])
                                else:
                                    context = MockContext([])

                                mock_message = MockMessage(chat_id, text)
                                mock_update = MockUpdate(mock_message, MockChat(chat_id))

                                # Call the handler
                                await telegram_sender.handle_ta_command(mock_update, context)

        except Exception as e:
            print(f"Telegram bot error: {e}")
            await asyncio.sleep(5)

async def main():
    telegram = TelegramSender(
        token=config["telegramToken"],
        chat_id=config["telegramChatId"],
        alert_chat_id=config["telegramAlertChatId"]
        if "telegramAlertChatId" in config and config["telegramAlertChatId"] != 0
        else config["telegramChatId"],
        bot_emoji=config["botEmoji"],
        top_emoji=config["topEmoji"],
        news_emoji=config["newsEmoji"],
    )

    reporter = ReportGenerator(
        telegram=telegram,
        alert_skip_threshold=config["alertSkipThreshold"],
        pump_emoji=config["pumpEmoji"],
        dump_emoji=config["dumpEmoji"],
    )

    alerter = BinancePumpAndDumpAlerter(
        api_url=config["apiUrl"],
        watchlist=[] if "watchlist" not in config else config["watchlist"],
        blacklist=[] if "blacklist" not in config else config["blacklist"],
        pairs_of_interest=config["pairsOfInterest"],
        chart_intervals=config["chartIntervals"],
        outlier_intervals=config["outlierIntervals"],
        top_report_intervals=config["topReportIntervals"],
        extract_interval=ConversionUtils.duration_to_seconds(config["extractInterval"]),
        retry_interval=ConversionUtils.duration_to_seconds(
            config["priceRetryInterval"]
        ),
        reset_interval=ConversionUtils.duration_to_seconds(config["resetInterval"]),
        top_pump_enabled=config["topPumpEnabled"],
        top_dump_enabled=config["topDumpEnabled"],
        additional_statistics_enabled=config["additionalStatsEnabled"],
        no_of_reported_coins=config["noOfReportedCoins"],
        dump_enabled=config["dumpEnabled"],
        check_new_listing_enabled=config["checkNewListingEnabled"],
        top_report_nearest_hour=config["topReportNearestHour"],
        telegram=telegram,
        report_generator=reporter,
    )

    # Start both telegram bot and alert system concurrently
    await asyncio.gather(
        run_telegram_bot(telegram),
        alerter.run()
    )


if __name__ == "__main__":
    asyncio.run(main())
