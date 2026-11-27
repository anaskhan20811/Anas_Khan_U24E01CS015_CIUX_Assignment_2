import os
from flask import Flask, jsonify, render_template, request, session
from data_service import load_people
from nlu import parse
from service import execute
from dialogue import enrich_with_context, update_state

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", "ciux-v3-dev-secret-key")
PEOPLE = load_people()


@app.get("/")
def index():
    return render_template("index.html", record_count=len(PEOPLE))


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    msg = payload.get("message", "")
    state = session.get("dialogue_state", {})

    raw_parsed = parse(msg, PEOPLE)

    # Check if user is replying with just a first name/nickname after a clarification prompt
    if raw_parsed["intent"] == "unknown" and state.get("last_result_ids"):
        token = msg.strip().lower()
        candidates = PEOPLE[PEOPLE["Person_ID"].isin(state["last_result_ids"])]
        matched = candidates[
            candidates["Name"].str.lower().str.contains(token, regex=False)
            | (candidates["Nickname"].str.lower() == token)
        ]
        if len(matched) == 1:
            r = matched.iloc[0]
            raw_parsed = {
                "intent": state.get("pending_intent", "birthday_search"),
                "entities": {"person_id": r["Person_ID"], "person_name": r["Name"]},
            }
            state.pop("last_result_ids", None)
            state.pop("pending_intent", None)

    parsed = enrich_with_context(raw_parsed, state)
    e = parsed.get("entities", {})

    # Detect ambiguous singular relationship query (e.g., "When is my nephew's birthday?")
    if (
        "relationship" in e
        and "person_id" not in e
        and "month" not in e
        and "relative_month" not in e
        and "relative_date" not in e
        and "date_range" not in e
        and parsed["intent"] in {"birthday_search", "person_place", "person_age"}
    ):
        matches = PEOPLE[PEOPLE["Relationship"].str.casefold() == e["relationship"].casefold()]
        if e.get("relationship_detail") == "Spouse":
            spouse = matches[matches["Relationship_Detail"].str.casefold() == "spouse"]
            if not spouse.empty:
                matches = spouse

        if len(matches) > 1:
            state["pending_intent"] = parsed["intent"]
            session["dialogue_state"] = update_state(parsed, state, matches["Person_ID"].tolist())
            names = ", ".join(matches["Name"].head(8).tolist())
            more = f" (and {len(matches) - 8} more)" if len(matches) > 8 else ""
            ans = f"I found {len(matches)} people with relationship '{e['relationship']}': {names}{more}. Which one do you mean?"
            return jsonify(answer=ans, debug=parsed, state=session["dialogue_state"])

    answer = execute(parsed, PEOPLE)
    session["dialogue_state"] = update_state(parsed, state)
    return jsonify(answer=answer, debug=parsed, state=session["dialogue_state"])


@app.post("/api/reset")
def reset():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/health")
def health():
    return jsonify(status="ok", records=len(PEOPLE), version="V3")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)