"""Run docker exec macbook-tracker python test_notification.py to send one test."""
import os
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import requests


def main():
    webhook = os.getenv("DISCORD_WEBHOOK_URL")
    if not webhook:
        raise SystemExit("DISCORD_WEBHOOK_URL is missing from the container environment.")

    # Avoid opening the running tracker's Chromium profile twice.
    with TemporaryDirectory() as profile:
        os.environ["MUSICMAGPIE_BROWSER_DATA_DIR"] = profile
        from src.discord_notifier import DiscordNotifier
        from src.listing import Listing

        bot = DiscordNotifier(webhook, None)
        listing = Listing({
            "title": 'Apple MacBook Air M1 2020 13" 8GB RAM 256GB SSD',
            "price": {"value": "275", "currency": "GBP"},
        })
        category = SimpleNamespace(name="MacBook Air M1", max_price=350)
        description, profitable = bot.build_description(listing, category, "eBay Price", False)
        embed = bot.build_embed(listing, description, 16711680 if profitable else 5814783,
                                "eBay MacBook Tracker • TEST")
        embed.pop("url", None)
        print(description)
        if not hasattr(bot, "backmarket"):
            print("This container predates Back Market support. Rebuild it from main.")
        elif not bot.backmarket.repo or not bot.backmarket.token:
            print("Check BACKMARKET_REPO and BACKMARKET_GITHUB_TOKEN in the container.")

    payload = {
        "content": "🧪 TEST — sample listing only",
        "embeds": [embed],
        "allowed_mentions": {"parse": []},
    }
    try:
        response = requests.post(webhook, json=payload, timeout=20)
        response.raise_for_status()
    except requests.RequestException as exc:
        # Request exception messages may contain the secret webhook URL.
        status = exc.response.status_code if exc.response is not None else type(exc).__name__
        raise SystemExit(f"Discord test failed ({status}).") from None
    print("Discord accepted the test notification.")


if __name__ == "__main__":
    main()
