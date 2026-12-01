# Skill: draft_reply

## Когда применять
После kb_search, если есть хотя бы одна статья.

## Вход
{"ticket": {...}, "kb_hits": [...], "locale": str}

## Выход
{"draft": str, "citations": [{"kb_id": str, "span": str}]}

## Ограничения
- Каждое утверждение — с цитатой.
- Нет обещаний сверх policy.
- Язык = locale.