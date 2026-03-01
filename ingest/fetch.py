import json
import time
import re
from pathlib import Path
import requests

API_URL = "https://en.wikivoyage.org/w/api.php"

BASE_DIR = Path(__file__).resolve().parent.parent
PAGES_FILE = BASE_DIR / "data" / "pages.txt"
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

def safe_filename(title: str) -> str:
    t = title.strip()
    t = re.sub(r"[<>:\"/\\|?*]", "_", t)
    t = re.sub(r"\s+", "_", t)
    return t[:120]  # keep it short

def fetch_page(title: str) -> dict:
    params = {
        "action": "query",
        "format": "json",
        "redirects": "1",
        "prop": "extracts|revisions",
        "explaintext": "1",
        "exsectionformat": "plain",
        "rvprop": "timestamp",
        "titles": title,
    }
    resp = requests.get(API_URL, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()

def main():
    if not PAGES_FILE.exists():
        raise FileNotFoundError(f"Missing {PAGES_FILE}")

    titles = [line.strip() for line in PAGES_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]

    print(f"Found {len(titles)} page titles.")
    for i, title in enumerate(titles, start=1):
        out_path = RAW_DIR / f"{safe_filename(title)}.json"
        if out_path.exists():
            print(f"[{i}/{len(titles)}] SKIP (cached): {title}")
            continue

        try:
            data = fetch_page(title)
            out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{i}/{len(titles)}] OK: {title} -> {out_path.name}")
        except Exception as e:
            print(f"[{i}/{len(titles)}] FAIL: {title} | {e}")

        time.sleep(1.0)  

if __name__ == "__main__":
    main()