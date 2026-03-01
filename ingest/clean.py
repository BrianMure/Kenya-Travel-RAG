import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)

META_PATH = CLEAN_DIR / "metadata.jsonl"

def extract_page_payload(raw_json: dict):
    query = raw_json.get("query", {})
    pages = query.get("pages", {})
    if not pages:
        return None

    #return the first page (there should be only one since we query by title)
    page = next(iter(pages.values()))
    title = page.get("title", "Unknown")
    extract = page.get("extract", "") or ""
    revisions = page.get("revisions", [])
    last_updated = None
    if revisions and isinstance(revisions, list):
        last_updated = revisions[0].get("timestamp")

    return title, extract, last_updated

def basic_clean(text: str) -> str:
    t = text.replace("\r\n", "\n")

    t = re.sub(r"\n{3,}", "\n\n", t)

    lines = []
    for line in t.splitlines():
        s = line.strip()
        if not s:
            lines.append("")
            continue
        if len(s) < 3:
            continue
        lines.append(s)

    t = "\n".join(lines)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t

def safe_filename(title: str) -> str:
    t = title.strip()
    t = re.sub(r"[<>:\"/\\|?*]", "_", t)
    t = re.sub(r"\s+", "_", t)
    return t[:120]

def main():
    raw_files = sorted(RAW_DIR.glob("*.json"))
    if not raw_files:
        raise FileNotFoundError(f"No raw json files found in {RAW_DIR}. Run fetch_pages.py first.")

    # Reset metadata file 
    META_PATH.write_text("", encoding="utf-8")

    processed = 0
    for fp in raw_files:
        raw = json.loads(fp.read_text(encoding="utf-8"))

        payload = extract_page_payload(raw)
        if not payload:
            print(f"SKIP: {fp.name} (no page payload)")
            continue

        title, extract, last_updated = payload
        if not extract.strip():
            print(f"SKIP: {title} (empty extract)")
            continue

        cleaned = basic_clean(extract)
        out_file = CLEAN_DIR / f"{safe_filename(title)}.txt"
        out_file.write_text(cleaned, encoding="utf-8")

        meta = {
            "source": "wikivoyage",
            "title": title,
            "last_updated": last_updated,
            "file": str(out_file.relative_to(BASE_DIR)).replace("\\", "/"),
        }
        with META_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(meta, ensure_ascii=False) + "\n")

        processed += 1
        print(f"OK: {title} -> {out_file.name}")

    print(f"\nDone. Clean docs: {processed}")
    print(f"Metadata: {META_PATH}")

if __name__ == "__main__":
    main()