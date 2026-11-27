from __future__ import annotations

import calendar
import re
import pandas as pd

MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}

RELATIONSHIP_ALIASES = {
    "wife": "Wife", "spouse": "Wife",
    "father": "Father", "dad": "Father", "appa": "Father",
    "mother": "Mother", "mom": "Mother", "amma": "Mother",
    "brother": "Brother", "brothers": "Brother", "bro": "Brother",
    "sister": "Sister", "sisters": "Sister", "sis": "Sister",
    "nephew": "Nephew", "nephews": "Nephew",
    "niece": "Niece", "nieces": "Niece",
    "uncle": "Uncle", "uncles": "Uncle",
    "aunt": "Aunt", "aunts": "Aunt",
    "cousin": "Cousin", "cousins": "Cousin",
    "friend": "Friend", "friends": "Friend",
    "colleague": "Colleague", "colleagues": "Colleague",
    "student": "Student", "students": "Student",
    "neighbour": "Neighbour", "neighbor": "Neighbour",
    "neighbours": "Neighbour", "neighbors": "Neighbour",
}


def contains_phrase(text: str, phrase: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(phrase.lower()) + r"(?!\w)", text) is not None


def _extract_person(df: pd.DataFrame, text: str) -> dict:
    nick_matches = []
    for _, r in df.iterrows():
        full = r["Name"].lower()
        nick = r["Nickname"].lower()
        if full and contains_phrase(text, full):
            return {"person_id": r["Person_ID"], "person_name": r["Name"]}
        if nick and len(nick) >= 3 and contains_phrase(text, nick):
            nick_matches.append((r["Person_ID"], r["Name"]))
    if len(nick_matches) == 1:
        return {"person_id": nick_matches[0][0], "person_name": nick_matches[0][1]}
    return {}


def _extract_relationship(text: str) -> dict:
    entities = {}
    for alias in sorted(RELATIONSHIP_ALIASES, key=len, reverse=True):
        if contains_phrase(text, alias):
            entities["relationship"] = RELATIONSHIP_ALIASES[alias]
            if alias == "wife" and "my wife" in text:
                entities["relationship_detail"] = "Spouse"
            break
    return entities


def _extract_temporal(text: str) -> dict:
    entities = {}
    if contains_phrase(text, "today"):
        entities["relative_date"] = "today"
    elif "day after tomorrow" in text:
        entities["relative_date"] = "day_after_tomorrow"
    elif contains_phrase(text, "tomorrow"):
        entities["relative_date"] = "tomorrow"
    elif "next 7 days" in text or "coming 7 days" in text:
        entities["date_range"] = "next_7_days"
    elif "next 30 days" in text or "upcoming" in text or "coming birthdays" in text:
        entities["date_range"] = "next_30_days"
    elif "this week" in text:
        entities["date_range"] = "this_week"
    elif "next week" in text:
        entities["date_range"] = "next_week"

    if "next month" in text:
        entities["relative_month"] = "next"
    elif "this month" in text:
        entities["relative_month"] = "this"
    else:
        for name, num in MONTHS.items():
            if contains_phrase(text, name):
                entities["month"] = num
                entities["month_name"] = calendar.month_name[num]
                break
    return entities


def _extract_place(df: pd.DataFrame, text: str) -> dict:
    for place in sorted(df["Place_of_Stay"].unique(), key=len, reverse=True):
        if place and contains_phrase(text, place.lower()):
            return {"place": place}
    return {}


def parse(message: str, people: pd.DataFrame) -> dict:
    text = re.sub(r"\s+", " ", (message or "").strip().lower())
    entities: dict = {}

    if not text:
        return {"intent": "empty", "entities": entities}

    if text in {"help", "what can i ask", "examples"} or "what can i ask" in text:
        return {"intent": "help", "entities": entities}

    entities.update(_extract_person(people, text))
    entities.update(_extract_relationship(text))
    entities.update(_extract_temporal(text))
    entities.update(_extract_place(people, text))

    if any(k in text for k in ["how many", "count", "number of"]):
        intent = "count_birthdays"
    elif any(k in text for k in ["where", "stay", "stays", "live", "lives", "place", "city"]):
        intent = "person_place"
    elif any(k in text for k in ["age", "how old"]):
        intent = "person_age"
    elif "upcoming" in text or "coming birthdays" in text or "next 30 days" in text or "next 7 days" in text:
        intent = "upcoming_birthdays"
    elif entities:
        intent = "birthday_search"
    else:
        intent = "unknown"

    return {"intent": intent, "entities": entities}