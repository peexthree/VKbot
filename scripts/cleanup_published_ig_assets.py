"""Удаляет из landing/assets/ уже опубликованные Reels и карусели (старше 2 дней после даты выхода)."""

from __future__ import annotations

import datetime
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bots.tg.ig_responder import CAROUSEL_QUEUE, REELS_QUEUE  # noqa: E402


def main() -> None:
    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    cutoff_dt = now_utc - datetime.timedelta(days=2)
    cutoff_date = cutoff_dt.date().isoformat()
    removed = []

    for item in REELS_QUEUE:
        pub_dt = datetime.datetime.fromisoformat(item["publish_at_utc"])
        if pub_dt < cutoff_dt:
            fname = item["video_url"].rsplit("/", 1)[-1]
            p = ROOT / "landing" / "assets" / "ig-reels" / fname
            if p.exists():
                p.unlink()
                removed.append(str(p.relative_to(ROOT)))

    for item in CAROUSEL_QUEUE:
        if item["publish_after"] < cutoff_date and item["slides"]:
            parts = item["slides"][0].split("/")
            if "ig-carousel" in parts:
                pack = parts[parts.index("ig-carousel") + 1]
                p = ROOT / "landing" / "assets" / "ig-carousel" / pack
                if p.exists():
                    shutil.rmtree(p)
                    removed.append(str(p.relative_to(ROOT)))

    if removed:
        print("Removed published assets:")
        for r in removed:
            print(" -", r)
    else:
        print("No expired published assets to remove.")


if __name__ == "__main__":
    main()
