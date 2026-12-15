"""Run docker exec macbook-tracker python test_notification.py to send one test."""
import argparse
import os
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true",
                        help="Use sample MusicMagpie prices and configured Back Market quotes.")
    args = parser.parse_args()
    webhook = os.getenv("DISCORD_WEBHOOK_URL")
    if not webhook:
        raise SystemExit("DISCORD_WEBHOOK_URL is missing from the container environment.")

    # Avoid opening the running tracker's Chromium profile twice.
    with TemporaryDirectory() as profile:
        os.environ["MUSICMAGPIE_BROWSER_DATA_DIR"] = profile
        from src.discord_notifier import DiscordNotifier
        from src.listing import Listing

        if args.preview:
            class PreviewNotifier(DiscordNotifier):
                def get_resell_prices(self, listing):
                    return {"good": 310, "poor": 240, "faulty": 110}

            print("Using sample MusicMagpie prices. Checking configured Back Market quotes.")
            bot = PreviewNotifier(webhook, None)
        else:
            print("Starting live pricing checks.")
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
        "content": "🧪 TEST — sample listing" + (" and simulated MusicMagpie prices" if args.preview else ""),
        "embeds": [embed],
        "allowed_mentions": {"parse": []},
    }
    try:
        print("Sending to Discord...")
        response = requests.post(webhook, params={"wait": "true"}, json=payload, timeout=20)
        response.raise_for_status()
    except requests.RequestException as exc:
        # Request exception messages may contain the secret webhook URL.
        status = exc.response.status_code if exc.response is not None else type(exc).__name__
        raise SystemExit(f"Discord test failed ({status}).") from None
    if response.status_code != 200 or not response.json().get("id"):
        raise SystemExit(f"Discord did not confirm a message (HTTP {response.status_code}).")
    print("Discord confirmed message", response.json()["id"])


if __name__ == "__main__":
    main()
