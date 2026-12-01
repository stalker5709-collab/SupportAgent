"""Сравнение трёх моделей на router-задаче. Для отчёта: latency + качество."""
import json
import time
from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

MODELS = ["phi3:mini", "qwen2.5:7b-instruct-q4_K_M", "llama3.1:8b-instruct-q4_K_M"]

TICKETS = [
    ("Не приходит возврат 5 дней", "refund"),
    ("Списали деньги дважды", "billing"),
    ("Не могу войти в аккаунт", "tech"),
    ("Спасибо за быструю доставку", "other"),
]

PROMPT = 'Классифицируй тикет: refund / billing / tech / other. Ответ JSON: {"category":"..."}'

print(f"{'Model':<35} {'Avg latency (s)':<16} {'Correct'}")
print("-" * 65)

for model in MODELS:
    correct, total_latency = 0, 0.0
    for text, expected in TICKETS:
        t0 = time.perf_counter()
        try:
            r = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": text},
                ],
                response_format={"type": "json_object"},
                timeout=60,
            )
            latency = time.perf_counter() - t0
            total_latency += latency
            parsed = json.loads(r.choices[0].message.content)
            if parsed.get("category") == expected:
                correct += 1
        except Exception as e:
            print(f"  {model} error: {e}")
    n = len(TICKETS)
    print(f"{model:<35} {total_latency/n:<16.2f} {correct}/{n}")