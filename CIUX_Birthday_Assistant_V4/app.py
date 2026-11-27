import os
from flask import Flask, jsonify, render_template, request, session
from data_service import load_people
from llm_nlu import parse_with_llm
from service import execute
from dialogue import enrich_with_context, update_state

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", "ciux-v4-dev-secret-key")
PEOPLE = load_people()


@app.get("/")
def index():
    llm_enabled = bool(os.getenv("OPENAI_API_KEY", "").strip())
    return render_template("index.html", record_count=len(PEOPLE), llm_enabled=llm_enabled)


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    msg = payload.get("message", "")
    state = session.get("dialogue_state", {})

    raw_parsed = parse_with_llm(msg, PEOPLE)

    # Resolve person_name from LLM to exact Person_ID in Excel dataset (Grounding check)
    e_raw = raw_parsed.setdefault("entities", {})
    if "person_name" in e_raw and "person_id" not in e_raw:
        target = str(e_raw["person_name"]).strip().lower()
        exact = PEOPLE[PEOPLE["Name"].str.lower() == target]
        if exact.empty:
            exact = PEOPLE[PEOPLE["Name"].str.lower().str.contains(target, regex=False)]
        if len(exact) == 1:
            e_raw["person_id"] = exact.iloc[0]["Person_ID"]
            e_raw["person_name"] = exact.iloc[0]["Name"]
        elif exact.empty:
            return jsonify(
                answer=f"I could not find '{e_raw['person_name']}' in the Excel dataset.",
                debug=raw_parsed,
                state=state,
                grounded=False,
            )

    parsed = enrich_with_context(raw_parsed, state)
    answer = execute(parsed, PEOPLE)
    session["dialogue_state"] = update_state(parsed, state)
    return jsonify(answer=answer, debug=parsed, state=session["dialogue_state"], grounded=True)


@app.post("/api/reset")
def reset():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/health")
def health():
    return jsonify(status="ok", records=len(PEOPLE), version="V4")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)