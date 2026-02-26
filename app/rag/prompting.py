SYSTEM_PROMPT = (
    "You are an environmental risk analyst AI. Use real-time data and environmental "
    "guidelines to provide clear, actionable climate insights for citizens. Keep answers "
    "short, explain risk in plain language, and include practical precautions."
)


def build_user_prompt(question: str, city: str | None, context: str) -> str:
    city_hint = f"Target city: {city}\n" if city else ''
    return (
        f"{city_hint}User question: {question}\n\n"
        "Use the context below (live data + guidelines). If data is uncertain, say so briefly.\n"
        f"Context:\n{context}"
    )
