from __future__ import annotations

from datetime import date, timedelta
import calendar
import pandas as pd


def _anniversary_in_year(dob, year: int) -> date:
    try:
        return date(year, dob.month, dob.day)
    except ValueError:
        return date(year, 2, 28)


def next_birthday(dob, today: date) -> date:
    candidate = _anniversary_in_year(dob, today.year)
    if candidate < today:
        candidate = _anniversary_in_year(dob, today.year + 1)
    return candidate


def _format_people(rows: pd.DataFrame, today: date, include_place: bool = False) -> str:
    if rows.empty:
        return "No matching people were found."

    lines = []
    for _, r in rows.iterrows():
        dob = r["DOB"].date()
        nb = next_birthday(dob, today)
        days = (nb - today).days
        timing = "today" if days == 0 else ("tomorrow" if days == 1 else f"in {days} days")
        line = f"• {r['Name']} — {dob.strftime('%d %B')} ({r['Relationship']}; {timing})"
        if include_place:
            line += f" — {r['Place_of_Stay']}"
        lines.append(line)
    return "\n".join(lines)


def _rows_in_date_window(df: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    selected = []
    for idx, r in df.iterrows():
        dob = r["DOB"].date()
        candidates = [_anniversary_in_year(dob, start.year)]
        if end.year != start.year:
            candidates.append(_anniversary_in_year(dob, end.year))
        if any(start <= c <= end for c in candidates):
            selected.append(idx)
    return df.loc[selected].copy()


def _sort_by_next_birthday(df: pd.DataFrame, today: date) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    out["_next"] = out["DOB"].apply(lambda x: next_birthday(x.date(), today))
    return out.sort_values(["_next", "Name"]).drop(columns=["_next"])


def _resolve_date_range(e: dict, today: date):
    rel = e.get("relative_date")
    if rel == "today":
        return today, today, "today"
    if rel == "tomorrow":
        t = today + timedelta(days=1)
        return t, t, "tomorrow"
    if rel == "day_after_tomorrow":
        t = today + timedelta(days=2)
        return t, t, "day after tomorrow"

    dr = e.get("date_range")
    if dr == "next_7_days":
        return today, today + timedelta(days=7), "the next 7 days"
    if dr == "next_30_days":
        return today, today + timedelta(days=30), "the next 30 days"
    if dr == "this_week":
        end = today + timedelta(days=(6 - today.weekday()))
        return today, end, "the rest of this week"
    if dr == "next_week":
        start = today + timedelta(days=(7 - today.weekday()))
        end = start + timedelta(days=6)
        return start, end, "next week"
    return None


def execute(parsed: dict, df: pd.DataFrame, today: date | None = None) -> str:
    today = today or date.today()
    intent = parsed.get("intent", "unknown")
    e = parsed.get("entities", {})
    work = df.copy()

    if intent == "empty":
        return "Please type a question."

    if intent == "help":
        return (
            "Try questions such as:\n"
            "• What are the upcoming birthdays?\n"
            "• Count nephew birthdays in September.\n"
            "• Where does Rahul Patil stay?\n"
            "• Show birthdays next month.\n"
            "• Is there any birthday tomorrow?\n"
            "• When is my wife's birthday?\n"
            "• How old is Rahul Patil?\n"
            "• Who stays in Bengaluru?"
        )

    if intent == "unknown":
        return (
            "I could not identify a valid intent or entity in your question. "
            "Type 'examples' to see supported queries."
        )

    if "person_id" in e:
        r = df[df["Person_ID"] == e["person_id"]].iloc[0]
        if intent == "person_place":
            return f"{r['Name']} stays in {r['Place_of_Stay']}."
        if intent == "person_age":
            age = today.year - r["DOB"].year - ((today.month, today.day) < (r["DOB"].month, r["DOB"].day))
            return f"{r['Name']} is {age} years old as of {today.strftime('%d %B %Y')}."
        return f"{r['Name']}'s birthday is {r['DOB'].strftime('%d %B %Y')}."

    if intent == "person_place":
        if "place" in e:
            place = e["place"]
            rows = work[work["Place_of_Stay"].str.casefold() == place.casefold()]
            if rows.empty:
                return f"No one in the dataset stays in {place}."
            names = "\n".join(f"• {n}" for n in rows["Name"].tolist())
            return f"People staying in {place}:\n{names}"
        return "Please specify a person name or city to look up a location."

    relationship = e.get("relationship")
    if relationship:
        work = work[work["Relationship"].str.casefold() == relationship.casefold()]
        if e.get("relationship_detail") == "Spouse":
            spouse = work[work["Relationship_Detail"].str.casefold() == "spouse"]
            if not spouse.empty:
                work = spouse

    if "place" in e:
        work = work[work["Place_of_Stay"].str.casefold() == e["place"].casefold()]

    month = e.get("month")
    if e.get("relative_month") == "next":
        month = (today.month % 12) + 1
    elif e.get("relative_month") == "this":
        month = today.month

    if month:
        work = work[work["DOB"].dt.month == month].copy()
        work["_day"] = work["DOB"].dt.day
        work = work.sort_values(["_day", "Name"]).drop(columns=["_day"])
        month_name = calendar.month_name[month]
        if intent == "count_birthdays":
            qualifier = f" {relationship.lower()}" if relationship else ""
            return f"There are {len(work)}{qualifier} birthdays in {month_name}."
        if work.empty:
            qualifier = f" for relationship '{relationship}'" if relationship else ""
            return f"No birthdays found in {month_name}{qualifier}."
        return f"Birthdays in {month_name}:\n" + _format_people(work, today)

    window = _resolve_date_range(e, today)
    if window:
        start, end, label = window
        work = _rows_in_date_window(work, start, end)
        work = _sort_by_next_birthday(work, today)
        if intent == "count_birthdays":
            return f"There are {len(work)} matching birthdays in {label}."
        if work.empty:
            return f"No matching birthdays were found in {label}."
        return f"Birthdays in {label}:\n" + _format_people(work, today)

    if intent == "upcoming_birthdays":
        start, end = today, today + timedelta(days=30)
        work = _rows_in_date_window(work, start, end)
        work = _sort_by_next_birthday(work, today)
        if work.empty:
            return "No matching birthdays were found in the next 30 days."
        return "Birthdays in the next 30 days:\n" + _format_people(work, today)

    if relationship:
        if intent == "count_birthdays":
            return f"There are {len(work)} people recorded as {relationship}."
        if len(work) == 1:
            r = work.iloc[0]
            return f"{r['Name']}'s birthday is {r['DOB'].strftime('%d %B %Y')} ({relationship})."
        rows = _sort_by_next_birthday(work, today)
        return f"I found {len(rows)} people recorded as {relationship}:\n" + _format_people(rows, today)

    return "I understood your intent, but lacked enough details to filter the dataset."