import logging

from datetime import datetime


class ReportGenerator:
    def __init__(
        self,
        telegram,
        alert_skip_threshold,
        pump_emoji="\U0001F7E2",  # 🟢
        dump_emoji="\U0001F534",  # 🔴
    ):
        self.telegram = telegram
        self.alert_skip_threshold = alert_skip_threshold
        self.pump_emoji = pump_emoji
        self.dump_emoji = dump_emoji

        self.logger = logging.getLogger("report-generator")

    async def send_pump_message(self, symbol, interval, change, price):
        await self.telegram.send_message(
            """\
{0} *{1} [{2} Interval]* | Change: _{3:.3f}%_ | Price: _{4:.10f}_

Open in [Binance Spot](https://www.binance.com/en/trade/{1})\
            """.format(
                self.pump_emoji, symbol, interval, change * 100, price
            ),
            is_alert_chat=False,
        )

    async def send_dump_message(self, symbol, interval, change, price):
        await self.telegram.send_message(
            """\
{0} *{1} [{2} Interval]* | Change: _{3:.3f}%_ | Price: _{4:.10f}_

Open in [Binance Spot](https://www.binance.com/en/trade/{1})\
            """.format(
                self.dump_emoji, symbol, interval, change * 100, price
            ),
            is_alert_chat=False,
        )

    async def send_new_listings(self, symbols_to_add):
        message = """\
*New Listings*"
{0} new pairs found, adding to monitored list."

*Adding Pairs:*\
            """.format(
            len(symbols_to_add)
        )

        message += "\n"
        for symbol in symbols_to_add:
            message += "- _{0}_\n".format(symbol)

        await self.telegram.send_news_message(message, is_alert_chat=True)

    async def send_pump_dump_message(
        self,
        asset,
        chart_intervals,
        outlier_intervals,
        current_time,
        dump_enabled=True,
    ):
        # Since all intervals now have the same change value (from initial price),
        # we check if the absolute change is >= 1% for individual alerts
        change = asset[list(chart_intervals.keys())[0]]["change_current"]  # Get change from any interval

        # Skip if change is less than 1%
        if abs(change) < 0.01:
            self.logger.debug(
                "Change for asset: %s is below 1%% threshold: %s. Skipping individual alert.",
                asset["symbol"],
                change,
            )
            return

        # Check spam prevention using change delta
        change_last = asset[list(chart_intervals.keys())[0]]["change_last"]
        change_delta = change - change_last

        # Skip alert if change delta is not big enough to avoid spam
        if abs(change_delta) < (self.alert_skip_threshold / 100):
            self.logger.debug(
                "Change delta for asset: %s is too small: %s. Skipping individual alert.",
                asset["symbol"],
                change_delta,
            )
            return

        # Determine if it's a pump or dump
        if change > 0:
            emoji = self.pump_emoji
            change_type = "Pump"
        elif change < 0 and dump_enabled:
            emoji = self.dump_emoji
            change_type = "Dump"
        else:
            return  # Skip if dumps are disabled and it's not a pump

        news_message = """\
{0} *{1}* | {2} Alert

Change: _{3:.3f}%_ from initial price
Price: _{4:.10f}_

Open in [Binance Spot](https://www.binance.com/en/trade/{1})\
            """.format(
            emoji,
            asset["symbol"],
            change_type,
            change * 100,
            asset["price"][-1],
        )

        await self.telegram.send_news_message(news_message)

    async def send_top_pump_dump_statistics_report(
        self,
        assets,
        interval,
        top_pump_enabled=True,
        top_dump_enabled=True,
        additional_stats_enabled=True,
        no_of_reported_coins=5,
    ):

        if not top_pump_enabled or not top_dump_enabled:
            return

        message = "*[{0} Interval]*\n\n".format(interval)

        if top_pump_enabled:
            pump_sorted_list = sorted(
                assets,
                key=lambda item: item[interval]["change_current"],
                reverse=True,
            )[0:no_of_reported_coins]

            message += "{0} *Top {1} Pumps*\n".format(
                self.pump_emoji, no_of_reported_coins
            )

            for asset in pump_sorted_list:
                message += "- {0}: _{1:.2f}_%\n".format(
                    asset["symbol"], asset[interval]["change_current"] * 100
                )
            message += "\n"

        if top_dump_enabled:
            dump_sorted_list = sorted(
                assets, key=lambda item: item[interval]["change_current"]
            )[0:no_of_reported_coins]

            message += "{0} *Top {1} Dumps*\n".format(
                self.dump_emoji, no_of_reported_coins
            )

            for asset in dump_sorted_list:
                message += "- {0}: _{1:.2f}_%\n".format(
                    asset["symbol"], asset[interval]["change_current"] * 100
                )

        if additional_stats_enabled:
            if top_pump_enabled or top_dump_enabled:
                message += "\n"
            message += self.generate_additional_statistics_report(assets, interval)

        await self.telegram.send_report_message(message, is_alert_chat=True)

    def generate_additional_statistics_report(self, assets, interval):
        up = 0
        down = 0
        sum_change = 0

        for asset in assets:
            if asset[interval]["change_current"] > 0:
                up += 1
            elif asset[interval]["change_current"] < 0:
                down += 1

            sum_change += asset[interval]["change_current"]

        avg_change = sum_change / len(assets)

        return "*Average Change:* {0:.2f}%\n {1} {2} / {3} {4}".format(
            avg_change * 100,
            self.pump_emoji,
            up,
            self.dump_emoji,
            down,
        )
