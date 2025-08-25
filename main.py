import argparse
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
from tqdm import tqdm
from src.config import load_keywords, load_sources
from src.harvest import harvest_source
from src.scoring import score_item

def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)

def to_markdown(rows, out_path: Path):
    headers = ["source_id", "source_name", "title", "url", "published", "score", "labels"]
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"]*len(headers)) + "|"]
    for r in rows:
        line = "| " + " | ".join([
            str(r.get("source_id","")),
            str(r.get("source_name","")),
            str(r.get("title","")).replace("|","-"),
            f"[link]({r.get('url','')})",
            str(r.get("published","")),
            f"{r.get('score',0):.2f}",
            ", ".join(r.get("labels",[]))
        ]) + " |"
        lines.append(line)
    out_path.write_text("\n".join(lines), encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(description="Michigan ISD/RESA News Harvester (on-demand)")
    ap.add_argument("--sources", default="config/sources.yaml", help="Path to sources YAML")
    ap.add_argument("--keywords", default="config/keywords.yaml", help="Path to keywords YAML")
    ap.add_argument("--out", default="reports", help="Output directory")
    ap.add_argument("--max_per_source", type=int, default=50, help="Max items per source")
    args = ap.parse_args()

    sources = load_sources(args.sources)
    kw = load_keywords(args.keywords)

    out_dir = Path(args.out); ensure_dir(out_dir)

    all_rows = []
    for s in tqdm(sources, desc="Sources"):
        try:
            items = harvest_source(s, kw, max_items=args.max_per_source)
            for it in items:
                it["score"], it["labels"] = score_item(it, kw)
                all_rows.append(it)
        except Exception as e:
            print(f"[WARN] {s.get('id')} failed: {e}")

    all_rows.sort(key=lambda r: (r.get("score",0), r.get("published_dt") or datetime(1970,1,1, tzinfo=timezone.utc)), reverse=True)

    if not all_rows:
        print("No items found. Try adding more sources/pages."); return

    df = pd.DataFrame([{
        "source_id": r.get("source_id"),
        "source_name": r.get("source_name"),
        "title": r.get("title"),
        "url": r.get("url"),
        "published": r.get("published"),
        "score": r.get("score"),
        "labels": ", ".join(r.get("labels",[])),
    } for r in all_rows])

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    csv_path = out_dir / f"{timestamp}_report.csv"
    md_path  = out_dir / f"{timestamp}_report.md"
    latest_csv = out_dir / "latest_report.csv"
    latest_md  = out_dir / "latest_report.md"

    df.to_csv(csv_path, index=False, encoding="utf-8")
    to_markdown(all_rows, md_path)

    latest_csv.write_text(csv_path.read_text(encoding="utf-8"), encoding="utf-8")
    latest_md.write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8")

    print(f"Wrote: {csv_path}")
    print(f"Wrote: {md_path}")
    print(f"Latest: {latest_csv}, {latest_md}")

if __name__ == "__main__":
    main()
