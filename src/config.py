import yaml
def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
def load_keywords(path):
    data = load_yaml(path)
    return data or {"cte_stem": [], "funding_signals": []}
def load_sources(path):
    data = load_yaml(path)
    if not isinstance(data, list):
        raise ValueError("sources.yaml must be a list of sources")
    return data
