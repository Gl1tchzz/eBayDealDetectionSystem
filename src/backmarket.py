"""Optional Back Market estimates from the private quote feed."""

import math
import os
import re
import time
from datetime import datetime, timezone

import requests


PROFILES = ("Flawless", "Good", "Used")


def listing_key(listing):
    # Keep these checks local. V1 can read 16GB as a screen and infer
    # the wrong year for a 15-inch M2 Air or an M3 Air.
    title = listing.title.lower()
    screens = set(re.findall(r'\b(13|14|15|16)(?:\.\d)?(?![\d.]|\s*gb)\s*(?:inch|in\b|["″”]|\'\'|\b)', title))
    years = set(re.findall(r"\b20\d{2}\b", title))
    ram = set(re.findall(r"\b(8|16|18|24|32|36|48|64|96|128)\s*gb\b", title))
    disks = {int(gb) if gb else int(tb) * 1024 for gb, tb in re.findall(
        r"\b(256|512|1024|2048|4096|8192)\s*gb\b|\b([1248])\s*tb\b", title
    )}
    if "128" in ram and not disks:
        ram.remove("128")
        disks.add(128)
    chips = set(re.findall(r"\bm\d+(?:\s*(?:pro|max|ultra))?\b", title))
    if any(len(values) != 1 for values in (screens, ram, disks, chips)) or len(years) > 1:
        return None
    model = listing.specs["model"]
    chip = next(iter(chips)).strip().upper()
    chip = re.sub(r"\s*(PRO|MAX|ULTRA)$", r" \1", chip)
    screen = next(iter(screens))
    year = next(iter(years), listing.specs["year"])
    if not years and model == "Air":
        if chip == "M3":
            year = "2024"
        elif chip == "M2" and screen == "15":
            year = "2023"
    return model, chip, year, screen, int(next(iter(ram))), next(iter(disks))


def index_quotes(data):
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("observations"), list):
        raise ValueError("Unsupported quote feed")
    index = {}
    for row in data["observations"]:
        try:
            if row["status"] != "captured" or row["currency"] != "GBP" or row["profile"] not in PROFILES:
                continue
            target = row["target"]
            key = (target["model"], target["chip"].upper(), str(target["year"]),
                   str(target["screen_inches"]).split(".")[0], int(target["ram_gb"]), int(target["storage_gb"]))
            amount = float(str(row["amount"]))
            observed = datetime.fromisoformat(row["observed_at"].replace("Z", "+00:00"))
            if not observed.tzinfo or not math.isfinite(amount) or amount <= 0:
                continue
            quotes = index.setdefault(key, {})
            profile = row["profile"]
            if profile not in quotes or observed > quotes[profile][0]:
                quotes[profile] = observed, amount
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            continue
    return index


class BackMarket:
    def __init__(self):
        self.repo = os.getenv("BACKMARKET_REPO")
        self.token = os.getenv("BACKMARKET_GITHUB_TOKEN")
        self.refresh_at = 0
        self.index = {}

    def refresh(self):
        try:
            response = requests.get(
                f"https://api.github.com/repos/{self.repo}/contents/quotes/backmarket.json",
                params={"ref": "codex/quote-data"},
                headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github.raw+json"},
                timeout=8,
            )
            response.raise_for_status()
            self.index = index_quotes(response.json())
            self.refresh_at = time.monotonic() + 3600
        except (requests.RequestException, ValueError) as error:
            self.refresh_at = time.monotonic() + 300
            print(f"[Back Market] Refresh failed ({type(error).__name__}). Retrying in five minutes.")

    def section(self, listing):
        if not self.repo or not self.token or listing.currency != "GBP":
            return ""
        key = listing_key(listing)
        if not key:
            return ""
        if time.monotonic() >= self.refresh_at:
            self.refresh()
        quotes = self.index.get(key)
        if not quotes:
            return ""
        model, chip, year, screen, ram, disk = key
        lines = ["**Back Market trade-in estimates**",
                 f'{model} {chip} · {year} · {screen}" · {ram}GB RAM · {disk}GB SSD']
        for profile in PROFILES:
            if profile in quotes:
                observed, amount = quotes[profile]
                date = observed.astimezone(timezone.utc).date()
                margin = amount - listing.price
                sign = "+" if margin >= 0 else "-"
                lines.append(f"{profile}: £{amount:.2f} ({sign}£{abs(margin):.2f}) · {date}")
        return "\n\n" + "\n".join(lines)
