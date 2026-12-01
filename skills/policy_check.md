# Skill: policy_check

## Когда применять
Всегда перед draft_reply; повторно — в Critic.

## Вход
{"category": str, "draft": str}

## Выход
{"compliant": bool, "violations": [str]}

## Правила
Загружаются из data/policies.json. Типы: forbidden_phrase, required_inclusion.