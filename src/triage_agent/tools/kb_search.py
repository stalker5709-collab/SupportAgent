import json
from pathlib import Path

KB_PATH = Path("data/kb.json")


def _load() -> list[dict]:
    if not KB_PATH.exists():
        return []
    return json.loads(KB_PATH.read_text(encoding="utf-8"))


def kb_search(query: str, locale: str = "ru", top_k: int = 5) -> list[dict]:
    """Простой поиск по пересечению токенов; прод — Qdrant+BM25."""
    if not query.strip():
        return []
    q_tokens = set(query.lower().split())
    hits = []
    for article in _load():
        a_tokens = set((article["title"] + " " + article["body"]).lower().split())
        overlap = len(q_tokens & a_tokens)
        if overlap > 0:
            hits.append({
                "kb_id": article["id"],
                "title": article["title"],
                "span": article["body"][:500],
                "score": round(overlap / max(len(q_tokens), 1), 3),
            })
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:top_k]