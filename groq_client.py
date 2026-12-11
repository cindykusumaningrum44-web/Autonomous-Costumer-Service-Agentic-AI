
from groq import Groq
from config.settings import GROQ_API_KEY, GROQ_MODEL

client = Groq(
    api_key=GROQ_API_KEY
)

def generate_response(prompt):
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are AURA, an autonomous "
                    "customer complaint response assistant."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        max_completion_tokens=500
    )

    return response.choices[0].message.content
