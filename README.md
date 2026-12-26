# Smart Research and Task Agent

A LangGraph agent for the **Career** domain. It researches news, explains concepts, calculates, tells the time and manages notes.

## Tools
| Tool | Purpose |
|---|---|
| `tavily_search` | Real-time results with source links |
| `wikipedia_lookup` | Background knowledge |
| `calculator` | Safe math using Python's `ast` (no `eval`) |
| `get_datetime` | Date, time and day in any time zone |
| `notes_manager` | Save, list, search, delete (stored in `notes.json`) |
| `skill_gap_analyzer` | Custom: job skill match % and skills to learn |

## Graph
```mermaid
graph LR
  START --> assistant
  assistant -->|tool call| tools
  tools --> assistant
  assistant -->|final answer| END
```
Conversation memory uses `InMemorySaver`, so follow-up questions work until you exit.

## Setup (Python 3.10+)
```bash
python -m venv venv
venv\Scripts\activate          # Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # Linux/Mac: cp .env.example .env
```
Put your free keys in `.env`: [Groq](https://console.groq.com) and [Tavily](https://tavily.com).

## Usage
```bash
python test_tools.py   # offline tool tests
python agent.py
```

Challenge scenario:
> Search for the latest news in my field, explain the main concept using Wikipedia, calculate how many days are left until the end of this month, and save a summary to my notes.

More prompts:
- What time is it in Tokyo?
- Show my notes / Search my notes for AI / Delete note 1
- My skills are Java, SQL, Android. A job needs SQL, Oracle APEX, PL/SQL. What is my gap?

"Days left" means last day of the month minus today (today not counted).
