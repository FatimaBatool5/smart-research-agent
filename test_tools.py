"""Offline tests (no API keys needed): python test_tools.py"""
import tempfile
from pathlib import Path

import tools

tools.NOTES_FILE = Path(tempfile.mkdtemp()) / "notes.json"

assert tools.calculator.invoke({"expression": "31 - 26"}) == "5"
assert "error" in tools.calculator.invoke({"expression": "__import__('os')"})
assert "Europe/London" in tools.get_datetime.invoke({"timezone": "Europe/London"})
assert "#1" in tools.notes_manager.invoke({"action": "save", "title": "AI", "content": "agents"})
assert "agents" in tools.notes_manager.invoke({"action": "search", "query": "agent"})
assert "Deleted" in tools.notes_manager.invoke({"action": "delete", "note_id": 1})
assert tools.notes_manager.invoke({"action": "list"}) == "No notes found."
assert "50%" in tools.skill_gap_analyzer.invoke(
    {"my_skills": "SQL, Java", "required_skills": "sql, python"})
print("All tool tests passed.")
