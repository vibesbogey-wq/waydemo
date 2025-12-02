import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from openai import OpenAI

# ---------- ENV ---------- #
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY байхгүй байна!")

client = OpenAI(api_key=OPENAI_API_KEY)

app = Flask(__name__)

# ---------- FAQ DATA ---------- #

FAQ_LIST = [
    {
        "q_keywords": ["цаг", "нээлттэй", "хаадаг", "working hours", "open"],
        "answer": "🕒 Манай ажиллах цаг: Даваа–Ням 10:00–20:00."
    },
    {
        "q_keywords": ["хаана", "байрладаг", "location", "address", "хаяг"],
        "answer": "📍 Хаяг: Улаанбаатар, … (бодит хаягаа бич)."
    },
    {
        "q_keywords": ["үнэ", "үнийн", "price", "хямдрал", "sale"],
        "answer": "💰 Үнийн мэдээлэл бүтээгдэхүүнээс хамаарна. Яг сонирхож буй бараагаа хэлбэл дэлгэрэнгүй үнэ илгээнэ."
    },
    # ... өөр FAQ-уудаа нэмж болно ...
]


def match_faq(user_message: str) -> str | None:
    text = user_message.lower()
    for item in FAQ_LIST:
        if any(kw.lower() in text for kw in item["q_keywords"]):
            return item["answer"]
    return None


def generate_ai_reply(user_message: str) -> str:
    # 1. FAQ таарах эсэх
    faq_answer = match_faq(user_message)
    if faq_answer:
        return faq_answer

    # 2. AI хариу
    system_prompt = """
You are an AI assistant for a Mongolian small business Facebook Page.

Business:
- Нэр: DIY BOOM
- Төрөл: Гар урлал, DIY материал, бэлэг дурсгал
- Байршил: Улаанбаатар, Монгол
- Ажиллах цаг: Даваа–Ням 10:00–20:00
- Хүргэлт: УБ дотор хүргэлттэй

Rules:
- Зөвхөн монголоор, энгийн найрсаг, богино (2–4 өгүүлбэр).
- Мэдэхгүй зүйлийг “яг одоо надад энэ мэдээлэл байхгүй байна” гэж хэл.
"""
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=0.6,
    )
    return completion.choices[0].message.content.strip()


# ---------- PUBLIC AI API ENDPOINT ---------- #

@app.post("/api/ai-reply")
def ai_reply():
    """
    ManyChat / өөр чат платформоос:
    POST /api/ai-reply
    { "text": "Хэрэглэгчийн асуулт", "user_id": "12345" }

    → { "reply": "AI-ийн хариу" }
    """
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()

    if not text:
        return jsonify({"error": "text field хоосон байна"}), 400

    try:
        answer = generate_ai_reply(text)
        return jsonify({"reply": answer})
    except Exception as e:
        # Log only, харин хэрэглэгчид энгийн мессеж өгнө
        print("AI ERROR:", e)
        return jsonify({
            "reply": "Одоогоор систем дээр алдаа гарлаа. Дараа дахин оролдоно уу."
        })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)