import json
from pathlib import Path
try:
    from mcp.server import Server
except Exception:
    Server = None
from src.config import load_keywords, load_sources
from src.harvest import harvest_source
from src.scoring import score_item
def create_server():
    srv = Server("mi-isd-harvester")
    @srv.tool()
    def list_sources(sources_path: str = "config/sources.yaml"):
        return load_sources(sources_path)
    @srv.tool()
    def update_keywords(keywords_path: str, yaml_text: str):
        Path(keywords_path).write_text(yaml_text, encoding="utf-8")
        return {"ok": True}
    @srv.tool()
    def run_harvester(sources_path: str = "config/sources.yaml",
                      keywords_path: str = "config/keywords.yaml",
                      max_per_source: int = 50):
        sources = load_sources(sources_path)
        kw = load_keywords(keywords_path)
        out = []
        for s in sources:
            items = harvest_source(s, kw, max_items=max_per_source)
            for it in items:
                it["score"], it["labels"] = score_item(it, kw)
                out.append(it)
        out.sort(key=lambda r: r.get("score",0), reverse=True)
        return out[:500]
    return srv
if __name__ == "__main__":
    if Server is None:
        print("Install the 'mcp' package to run this server."); raise SystemExit(1)
    srv = create_server(); srv.run()
