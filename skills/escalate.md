# Skill: escalate

## Когда применять
critic_verdict=escalate, injection_detected, router_confidence<0.6,
iteration≥2, policy violation.

## Вход
{"reason": str, "context": dict}

## Выход
{"action": "escalate", "escalation_reason": str}