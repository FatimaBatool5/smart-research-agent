"""The six tools used by the agent."""
import ast
import json
import math
import operator
import os
from calendar import monthrange
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from langchain_core.tools import tool
from tavily import TavilyClient

NOTES_FILE = Path(__file__).with_name("notes.json")


# 1. Tavily Search
@tool
def tavily_search(query: str, topic: str = "news") -> str:
    """Search the web for current information. topic is 'news' or 'general'."""
    try:
        client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
        topic = topic if topic in ("news", "general") else "general"
        results = client.search(query, topic=topic, max_results=5)["results"]
        return "\n\n".join(
            f"{r['title']}\n{r.get('published_date', '')}\n{r['content'][:400]}\nSource: {r['url']}"
            for r in results
        ) or "No results found."
    except Exception as e:
        return f"Search failed: {e}"


# 2. Wikipedia
@tool
def wikipedia_lookup(topic: str) -> str:
    """Get background knowledge on a concept from Wikipedia."""
    try:
        response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query", "format": "json", "generator": "search",
                "gsrsearch": topic, "gsrlimit": 1, "prop": "extracts|info",
                "exintro": 1, "explaintext": 1, "inprop": "url",
            },
            headers={"User-Agent": "SmartResearchAgent/1.0 (student project)"},
            timeout=15,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages")
        if not pages:
            return "No Wikipedia article found."
        page = next(iter(pages.values()))
        return f"{page['title']}\n{page['extract'][:1500]}\nSource: {page['fullurl']}"
    except Exception as e:
        return f"Wikipedia lookup failed: {e}"


# 3. Calculator (walks the syntax tree, never calls eval)
OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}
FUNCTIONS = {"sqrt": math.sqrt, "round": round, "abs": abs, "min": min, "max": max}


def _evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 100 or abs(left) > 1e6):
            raise ValueError("power is too large")
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_evaluate(node.operand))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in FUNCTIONS and not node.keywords):
        return FUNCTIONS[node.func.id](*[_evaluate(a) for a in node.args])
    raise ValueError("unsupported expression")


@tool
def calculator(expression: str) -> str:
    """Calculate a math expression, e.g. '31 - 26' or 'round((45/60)*100, 1)'."""
    try:
        if len(expression) > 200:
            raise ValueError("expression is too long")
        return str(_evaluate(ast.parse(expression, mode="eval").body))
    except Exception as e:
        return f"Calculation error: {e}"


# 4. Date and Time
@tool
def get_datetime(timezone: str = "Asia/Karachi") -> str:
    """Current date, time and day for an IANA time zone such as 'Europe/London'."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except Exception:
        return f"Unknown time zone: {timezone}"
    last_day = monthrange(now.year, now.month)[1]
    return (f"{now:%A, %d %B %Y, %H:%M} ({timezone}). "
            f"Today is day {now.day}; this month ends on day {last_day}.")


# 5. Notes Manager
def _load() -> list:
    if NOTES_FILE.exists():
        return json.loads(NOTES_FILE.read_text(encoding="utf-8"))
    return []


@tool
def notes_manager(action: str, title: str = "", content: str = "",
                  query: str = "", note_id: int = 0) -> str:
    """Manage notes. action: 'save' (title, content), 'list',
    'search' (query) or 'delete' (note_id)."""
    notes = _load()
    if action == "save":
        if not content:
            return "Nothing to save: content is empty."
        new_id = max((n["id"] for n in notes), default=0) + 1
        notes.append({"id": new_id, "title": title or "Untitled", "content": content,
                      "created": datetime.now().isoformat(timespec="seconds")})
        message = f"Saved note #{new_id}."
    elif action == "delete":
        remaining = [n for n in notes if n["id"] != note_id]
        if len(remaining) == len(notes):
            return f"No note with id {note_id}."
        notes, message = remaining, f"Deleted note #{note_id}."
    elif action in ("list", "search"):
        q = query.lower() if action == "search" else ""
        found = [n for n in notes if q in (n["title"] + n["content"]).lower()]
        return "\n".join(f"#{n['id']} {n['title']} ({n['created']}): {n['content']}"
                         for n in found) or "No notes found."
    else:
        return "Unknown action. Use save, list, search or delete."
    NOTES_FILE.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    return message


# 6. Custom tool (Career domain)
@tool
def skill_gap_analyzer(my_skills: str, required_skills: str) -> str:
    """Compare comma-separated user skills with a job's required skills."""
    mine = {s.strip().lower() for s in my_skills.split(",") if s.strip()}
    needed = {s.strip().lower() for s in required_skills.split(",") if s.strip()}
    if not needed:
        return "Please give the required skills."
    matched, missing = sorted(needed & mine), sorted(needed - mine)
    return (f"Match: {100 * len(matched) / len(needed):.0f}%\n"
            f"Matched: {', '.join(matched) or 'none'}\n"
            f"To learn: {', '.join(missing) or 'none'}")


TOOLS = [tavily_search, wikipedia_lookup, calculator, get_datetime,
         notes_manager, skill_gap_analyzer]
