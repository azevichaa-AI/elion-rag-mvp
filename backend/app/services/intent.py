import re

INTENT_RULES: list[tuple[str, list[str]]] = [
    ("tax_deduction", ["налог", "вычет", "справк", "стоимост", "ндфл"]),
    ("summer_school", ["летн", "лош", "школ", "проектн", "смен"]),
    ("biology_olymp", ["биолог", "олимпиад", "физтех по биологии"]),
    ("chemistry_olymp", ["хими", "олимпиад", "физтех по химии"]),
    ("admission", ["поступ", "бакалавр", "егэ", "мест", "прием", "приём", "балл"]),
    ("contacts", ["контакт", "телефон", "email", "почт", "куда писать"]),
]

AMBIGUOUS_RULES = [
    (re.compile(r"\b(когда|расписание|даты|школа)\b", re.I), "Вам нужна информация о летней школе, олимпиаде по биологии, олимпиаде по химии или поступлении на бакалавриат?"),
    (re.compile(r"\b(олимпиад[а-я]*)\b", re.I), "Уточните, пожалуйста: вас интересует олимпиада по биологии или по химии?"),
]


def detect_intent(message: str) -> tuple[str, bool, str | None]:
    m = message.lower()
    scores: dict[str, int] = {}
    for intent, keywords in INTENT_RULES:
        scores[intent] = sum(1 for kw in keywords if kw in m)

    best_intent = max(scores, key=scores.get) if scores else "general"
    if scores.get(best_intent, 0) == 0:
        best_intent = "general"

    # If only broad words are present, ask a clarification instead of guessing.
    if best_intent == "general" or (best_intent == "summer_school" and "школ" in m and not any(x in m for x in ["летн", "лош", "проектн", "биолог", "хими"])):
        for pattern, question in AMBIGUOUS_RULES:
            if pattern.search(m):
                return best_intent, True, question

    if "олимпиад" in m and "биолог" not in m and "хими" not in m:
        return "general", True, "Уточните, пожалуйста: вас интересует олимпиада по биологии или по химии?"

    return best_intent, False, None
