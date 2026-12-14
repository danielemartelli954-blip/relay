"""Read a handoff.link with the standard library only: python parser.py <file>"""
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
if not data["version"].startswith("1."):
    sys.exit("unsupported version")
print(data["project_summary"])
for task in data["open_tasks"]:
    print(f"- [{task['priority']}] {task['title']}")
for fact in data["facts"]:
    mark = "CHECK AGAIN " if fact["status"] in ("stale", "invalidated") else ""
    print(f"- {mark}{fact['statement']}")
