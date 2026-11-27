from __future__ import annotations

import json
import os
from nlu import parse as rule_parse

SYSTEM_PROMPT = """You are an NLU parser for a family birthday assistant.
Extract ONLY valid JSON with keys: "intent" and "entities".
Allowed intents: birthday_search, count_birthdays, person_place, person_age, help, unknown.
Allowed entity keys: person_name, relationship, month (1-12), relative_month ("this" or "next"), relative_date ("today" or "tomorrow"), date_range ("next_7_days", "next_30_days", "this_week", "next_week"), place.
Never invent people, dates, or facts."""


def parse_with_llm(utterance: str, df) -> dict:
    """Use OpenAI LLM for NLU if OPENAI_API_KEY is configured, else fallback to deterministic NLU."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        res = rule_parse(utterance, df)
        res["nlu_source"] = "deterministic_fallback (no OPENAI_API_KEY set)"
        return res

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        completion = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": utterance},
            ],
        )
        raw_json = completion.choices[0].message.content or "{}"
        parsed = json.loads(raw_json)
        if not isinstance(parsed, dict) or "intent" not in parsed:
            raise ValueError("Invalid JSON structure from LLM")
        parsed.setdefault("entities", {})
        parsed["nlu_source"] = "openai_llm"
        return parsed
    except Exception as exc:
        res = rule_parse(utterance, df)
        res["nlu_source"] = f"fallback_after_error ({type(exc).__name__})"
        return res