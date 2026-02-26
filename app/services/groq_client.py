from __future__ import annotations

from dotenv import dotenv_values
from groq import Groq

from app.config import ENV_FILE_PATH, Settings
from app.rag.prompting import SYSTEM_PROMPT


def complete_with_groq(user_prompt: str) -> str:
    settings = Settings()
    groq_api_key = (settings.groq_api_key or '').strip().strip('"').strip("'")

    if not groq_api_key:
        env_values = dotenv_values(str(ENV_FILE_PATH))
        groq_api_key = str(env_values.get('GROQ_API_KEY') or '').strip().strip('"').strip("'")

    if not groq_api_key:
        return (
            'Groq API key is not configured. Add GROQ_API_KEY to backend/.env to enable AI copilot responses.'
        )

    try:
        client = Groq(api_key=groq_api_key)
        response = client.chat.completions.create(
            model=settings.groq_model,
            temperature=0.2,
            max_tokens=400,
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'content': user_prompt},
            ],
        )
        return response.choices[0].message.content or 'No response generated.'
    except Exception as exc:
        return f'Groq request failed: {exc}'
