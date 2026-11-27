from __future__ import annotations


def enrich_with_context(parsed: dict, state: dict) -> dict:
    """Carry forward omitted entities from dialogue state when appropriate."""
    intent = parsed.get("intent", "unknown")
    e = parsed.setdefault("entities", {})

    if intent in {"empty", "help", "unknown"}:
        return parsed

    if "person_id" not in e:
        if "relationship" not in e and state.get("relationship") is not None:
            if not any(k in e for k in ("relative_date", "date_range")):
                e["relationship"] = state["relationship"]
                if state.get("relationship_detail"):
                    e["relationship_detail"] = state["relationship_detail"]

        if "month" not in e and "relative_month" not in e and not any(k in e for k in ("relative_date", "date_range")):
            if state.get("month") is not None and "relationship" in e:
                e["month"] = state["month"]
                if state.get("month_name"):
                    e["month_name"] = state["month_name"]

    return parsed


def update_state(parsed: dict, state: dict, last_result_ids: list[str] | None = None) -> dict:
    """Update session dialogue state after a turn."""
    intent = parsed.get("intent", "unknown")
    if intent in {"empty", "help", "unknown"}:
        return state

    new_state = dict(state)
    e = parsed.get("entities", {})

    for key in ("month", "month_name", "relationship", "relationship_detail", "person_id", "person_name", "place"):
        if key in e:
            new_state[key] = e[key]

    if "relative_month" in e:
        new_state.pop("month", None)
        new_state.pop("month_name", None)

    if last_result_ids is not None:
        new_state["last_result_ids"] = last_result_ids

    return new_state