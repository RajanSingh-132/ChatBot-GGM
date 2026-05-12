import os
import time
from dotenv import load_dotenv
from groq import Groq
from prompt import build_prompt
from utils.request_tracker import tracker

# ✅ Load env
load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    raise ValueError("GROQ_API_KEY missing")

# ✅ Groq client
client = Groq(api_key=API_KEY)

if hasattr(tracker, 'groq_hit'):
    tracker.groq_hit()

def generate_ai_response(user_id: str, message: str, history=None) -> str:
    """
    Generate AI response using Groq with retry + error handling
    """

    prompt = build_prompt(message, history)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant specialized in AI, Machine Learning, and Cricket."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1024
        )

        return response.choices[0].message.content

    except Exception as e:
        error_text = str(e)
        print("AI Error:", error_text)

        # ✅ Handle rate limit with retry
        if "429" in error_text or "rate_limit" in error_text.lower():
            try:
                time.sleep(2)

                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": "You are a helpful AI assistant specialized in AI, Machine Learning, and Cricket."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=1024
                )
                return response.choices[0].message.content

            except Exception as retry_error:
                print("Retry failed:", retry_error)
                return "AI service temporarily unavailable. Please try again later."

        return "AI service is temporarily unavailable."