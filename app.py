import os
from flask import Flask, render_template, request, jsonify, Response
from openai import OpenAI
from knowledge_base import KnowledgeBase
from due_dates import DueDateHelper
import json

app = Flask(__name__)
client = OpenAI()
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-5-mini")

kb = KnowledgeBase(root_dir="INT101", data_path="data.json")
due = DueDateHelper(base_dir="INT101")

@app.route("/")
def index():
    return render_template("index.html")

def build_context(chunks):
    if not chunks:
        return "No directly relevant excerpts were found in the materials."
    parts = []
    for c in chunks:
        parts.append(f"Source: {c['source']}\n{c['content']}")
    return "\n\n---\n\n".join(parts)

def make_messages(user_message, context_text, due_info=None):
    system_prompt = (
        "You are a professional, helpful course assistant for INT101 at AIPC.\n\n"
        "Answer only from the course materials (slides, assessment guides) and the due-dates file.\n"
        "If the materials do not specify, say so politely and offer general guidance.\n"
        "Write in clear paragraphs; avoid excessive symbols.\n"
    )
    user_payload = f"Course excerpts:\n{context_text}\n\n"
    if due_info:
        user_payload += f"Due-date information: {due_info}\n\n"
    user_payload += f"Question: {user_message}"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_payload},
    ]

@app.post("/chat")
def chat():
    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"reply": "Please enter a question."})
    context = kb.search(user_message, top_k=6)
    context_text = build_context(context)
    due_info = due.lookup(user_message)

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=make_messages(user_message, context_text, due_info)
        )
        reply = resp.choices[0].message.content
    except Exception as e:
        print("OpenAI error:", repr(e))
        reply = "Sorry, I could not contact the OpenAI API. Please check the API key."

    return jsonify({"reply": reply})

# Optional: compatibility with your existing main.js which POSTs to /api/chat and expects a stream.
@app.post("/api/chat")
def api_chat():
    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        def gen_err():
            yield json.dumps({"error": "empty message"}) + "\n"
        return Response(gen_err(), mimetype="text/plain")

    context = kb.search(user_message, top_k=6)
    context_text = build_context(context)
    due_info = due.lookup(user_message)

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=make_messages(user_message, context_text, due_info)
        )
        reply = resp.choices[0].message.content
    except Exception as e:
        print("OpenAI error:", repr(e))
        def gen_err():
            yield json.dumps({"error": "openai error"}) + "\n"
        return Response(gen_err(), mimetype="text/plain")

    def gen():
        yield json.dumps({"delta": reply}) + "\n"
        yield json.dumps({"done": True}) + "\n"
    return Response(gen(), mimetype="text/plain")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting on http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)