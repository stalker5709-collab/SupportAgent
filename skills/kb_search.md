# Skill: kb_search

## Когда применять
Planner включил шаг `kb_search`.

## Вход
{"query": str, "locale": str, "top_k": int}

## Выход
[{"kb_id": str, "title": str, "span": str, "score": float}]

## Ограничения
- top_k ≤ 5.
- Score — нормализованное пересечение токенов.
- Production: гибридный поиск Qdrant + BM25 + reranker.