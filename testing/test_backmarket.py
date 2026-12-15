import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import requests

from src.backmarket import index_quotes, listing_key
from src.discord_notifier import DiscordNotifier
from src.listing import Listing


def listing(title='MacBook Air M1 13" 8GB 256GB'):
    return Listing({"title": title, "price": {"value": "300"}})


ROW = {
    "target": dict(model="Air", chip="M1", year=2020, screen_inches="13.3",
                   ram_gb=8, storage_gb=256),
    "profile": "Good", "amount": "320", "currency": "GBP", "status": "captured",
    "observed_at": "2026-01-02T12:00:00Z",
}


class QuoteTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, BACKMARKET_REPO="example/feed", BACKMARKET_GITHUB_TOKEN="test"):
            self.bot = DiscordNotifier("fixed", "auction")
        self.category = SimpleNamespace(name="Air", max_price=350)

    def test_specs(self):
        self.assertIsNone(listing_key(listing("MacBook Pro M1 Pro 16GB 512GB")))
        self.assertEqual(listing_key(listing('MacBook Pro M3 Pro 18GB 14.2" 1TB')),
                         ("Pro", "M3 PRO", "2023", "14", 18, 1024))
        self.assertEqual(listing_key(listing('MacBook Air M2 15" 8GB 512GB'))[2], "2023")

    def test_latest_valid_quote(self):
        rows = [ROW, dict(ROW, amount="200", observed_at="2026-01-01T12:00:00Z")]
        for change in [dict(status="blocked"), dict(status="needs_input"), dict(currency="USD"),
                       dict(amount="NaN"), dict(amount="-1")]:
            rows.append(dict(ROW, observed_at="2026-01-03T12:00:00Z", **change))
        index = index_quotes(dict(schema_version=1, observations=rows))
        self.assertEqual(index[listing_key(listing())]["Good"][1], 320)
        self.assertNotIn(listing_key(listing('MacBook Air M1 13" 8GB 512GB')), index)

    @patch("src.backmarket.requests.get")
    def test_both_channels_and_cache(self, get):
        get.return_value.json.return_value = dict(schema_version=1, observations=[ROW])
        with patch.object(self.bot, "post_to_discord") as post, patch.object(
            self.bot, "get_resell_prices", side_effect=[{"poor": 310}, None, {"poor": 250}]
        ):
            self.bot.send_listing(listing(), self.category)
            self.bot.send_auction_listing(listing(), self.category)
            self.bot.send_listing(listing(), self.category)
        get.assert_called_once()
        fixed, auction, low = [call.kwargs for call in post.call_args_list]
        self.assertIn("@everyone", fixed["content"])
        self.assertIn("MusicMagpie", fixed["embed"]["description"])
        self.assertNotIn("@everyone", low["content"])
        self.assertNotIn("unavailable", auction["embed"]["description"])
        for call in (fixed, auction, low):
            self.assertIn("Good: £320.00 (+£20.00) · 2026-01-02", call["embed"]["description"])

    @patch("src.backmarket.requests.get", side_effect=requests.Timeout)
    def test_failure_preserves_musicmagpie(self, get):
        with patch.object(self.bot, "get_resell_prices", return_value={"poor": 310}):
            for _ in range(2):
                description, profitable = self.bot.build_description(listing(), self.category, "Price", False)
                self.assertTrue(profitable)
                self.assertIn("MusicMagpie", description)
        get.assert_called_once()
