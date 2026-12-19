"""Personal learning memory and the built-in beginner course.

Stored in the companion settings folder (`learning.json`), NOT in a project's `.relay/state.db`: what a
person has learned belongs to the person, not to one repository, and the project database must not change.
The person can see, correct, delete, switch off or block topics. Nothing personal is stored beyond what
the lessons need: topic, level, lessons done, wrong-answer counts and a few declared preferences.
"""
from __future__ import annotations

import re
import time

from . import companion_core as core

COURSES: dict[str, dict] = {
    "python-basics": {
        "title": "Python da zero",
        "keywords": ["python"],
        "lessons": [
            {"id": "variabili", "title": "Variabili",
             "explain": "Una variabile è un'etichetta attaccata a un valore. In Python la crei con `=`: `eta = 20`. "
                        "Puoi cambiarla quando vuoi: `eta = eta + 1` prende il valore attuale, aggiunge 1 e rimette l'etichetta sul risultato.",
             "example": "x = 4\nx = x + 1\nprint(x)   # stampa 5",
             "question": "Dopo `x = 4` e poi `x = x + 2`, che valore ha x?", "accept": ["6"],
             "hint": "Parti da 4 e aggiungi 2."},
            {"id": "tipi", "title": "Tipi di dato",
             "explain": "Ogni valore ha un tipo: `7` è un `int` (numero intero), `3.5` è un `float` (numero con la virgola), "
                        "`'ciao'` è una `str` (testo). Il tipo decide cosa puoi farci: i numeri si sommano, i testi si uniscono.",
             "example": "type(7)      # int\ntype(3.5)    # float\ntype('ciao') # str",
             "question": "Che tipo ha il valore `3.5`? Rispondi int, float o str.", "accept": ["float"],
             "hint": "Ha la virgola, quindi non è un intero."},
            {"id": "condizioni", "title": "Condizioni",
             "explain": "`if` fa scegliere al programma. Se la condizione è vera esegue il blocco indentato, altrimenti passa a `else`.",
             "example": "if 3 > 5:\n    print('a')\nelse:\n    print('b')",
             "question": "Cosa stampa questo codice? `if 3 > 5: print('a')` e `else: print('b')`. Rispondi con la lettera.",
             "accept": ["b"], "hint": "3 è maggiore di 5? Se no, vale l'else."},
            {"id": "cicli", "title": "Cicli",
             "explain": "`for` ripete delle istruzioni. `range(3)` produce 0, 1, 2: parte da zero e si ferma prima di 3.",
             "example": "for i in range(3):\n    print(i)",
             "question": "Cosa stampa `for i in range(3): print(i)`? Scrivi i numeri separati da spazio.",
             "accept": ["0 1 2"], "hint": "Si parte da 0 e si finisce prima di 3."},
            {"id": "funzioni", "title": "Funzioni",
             "explain": "Una funzione è un blocco di codice con un nome. `def` la definisce, `return` restituisce il risultato.",
             "example": "def somma(a, b):\n    return a + b\n\nsomma(2, 3)   # 5",
             "question": "Con `def somma(a, b): return a + b`, quanto vale `somma(2, 3)`?", "accept": ["5"],
             "hint": "La funzione somma i due valori che le passi."},
        ],
    },
}


def _data() -> dict:
    base = {"enabled": True, "blocked": [], "preferences": {}, "topics": {}}
    return {**base, **core._read("learning.json", {})}


def _save(data: dict) -> None:
    core._write("learning.json", data)


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


def enabled() -> bool:
    return bool(_data()["enabled"])


def set_enabled(on: bool) -> None:
    data = _data()
    data["enabled"] = bool(on)
    _save(data)
    core.audit("learning_" + ("on" if on else "off"), actor="user")


def block(topic: str) -> None:
    data = _data()
    key = _norm(topic)
    if key not in data["blocked"]:
        data["blocked"].append(key)
    data["topics"].pop(key, None)
    _save(data)
    core.audit("learning_block", {"topic": key}, actor="user")


def topic_for(text: str) -> str | None:
    """The built-in course a sentence is about, if any."""
    low = text.lower()
    for key, course in COURSES.items():
        if any(word in low for word in course["keywords"]):
            return key
    return None


def _topic(data: dict, key: str) -> dict:
    return data["topics"].setdefault(key, {"title": COURSES.get(key, {}).get("title", key), "level": None, "goal": None,
                                           "done": [], "wrong": {}, "updated": 0})


def record_topic(key: str, title: str | None = None, goal: str | None = None, level: str | None = None) -> bool:
    """Remember that the person is studying something. False if memory is off or the topic is blocked."""
    data = _data()
    key = _norm(key)
    if not data["enabled"] or key in data["blocked"]:
        return False
    entry = _topic(data, key)
    entry.update({k: v for k, v in (("title", title), ("goal", goal), ("level", level)) if v})
    entry["updated"] = round(time.time())
    _save(data)
    return True


def show() -> list[dict]:
    data = _data()
    rows = [{"topic": k, **v} for k, v in data["topics"].items()]
    rows.append({"topic": "(settings)", "enabled": data["enabled"], "blocked": data["blocked"], "preferences": data["preferences"]})
    return rows


def correct(topic: str, field: str, value: str) -> bool:
    if field not in ("title", "level", "goal"):
        raise ValueError("you can correct title, level or goal")
    data = _data()
    if topic not in data["topics"]:
        return False
    data["topics"][topic][field] = value[:200]
    _save(data)
    core.audit("learning_correct", {"topic": topic, "field": field}, actor="user")
    return True


def forget(topic: str | None = None) -> int:
    data = _data()
    if topic is None:
        count = len(data["topics"])
        data["topics"] = {}
    else:
        count = 1 if data["topics"].pop(topic, None) is not None else 0
    _save(data)
    core.audit("learning_forget", {"topic": topic or "all", "removed": count}, actor="user")
    return count


# ---- course engine --------------------------------------------------------------------------------------------

def _lessons(key: str) -> list[dict]:
    return COURSES[key]["lessons"]


def progress(key: str) -> tuple[list[str], dict | None]:
    done = _data()["topics"].get(key, {}).get("done", [])
    nxt = next((item for item in _lessons(key) if item["id"] not in done), None)
    return done, nxt


def mark_asked(key: str, lesson_id: str) -> None:
    data = _data()
    if data["enabled"] and _norm(key) not in data["blocked"]:
        entry = _topic(data, key)
        entry["asked"], entry["updated"] = lesson_id, round(time.time())
        _save(data)


def asked(key: str) -> str | None:
    return _data()["topics"].get(key, {}).get("asked")


def pending(window: int = 1800) -> tuple[str, str] | None:
    """A lesson question asked in the last half hour and not answered yet, so a bare short reply can be read as its answer."""
    now = time.time()
    for key, entry in _data()["topics"].items():
        if key in COURSES and entry.get("asked") and now - entry.get("updated", 0) <= window \
                and entry["asked"] not in entry.get("done", []):
            return key, entry["asked"]
    return None


def lesson_text(key: str, lesson: dict) -> str:
    number = [item["id"] for item in _lessons(key)].index(lesson["id"]) + 1
    return (f"Lezione {number}/{len(_lessons(key))}: {lesson['title']}\n\n{lesson['explain']}\n\nEsempio:\n{lesson['example']}\n\n"
            f"Verifichiamo: {lesson['question']}")


def recap(key: str) -> str | None:
    """What was already covered, so a new session does not start over."""
    done, nxt = progress(key)
    if not done:
        return None
    titles = [item["title"].lower() for item in _lessons(key) if item["id"] in done]
    said = "Abbiamo già affrontato: " + ", ".join(titles) + "."
    return said + (f" Oggi possiamo passare a: {nxt['title'].lower()}." if nxt else " Il corso è completo.")


def gaps(key: str) -> list[str]:
    wrong = _data()["topics"].get(key, {}).get("wrong", {})
    return [item["title"] for item in _lessons(key) if wrong.get(item["id"], 0) >= 2]


def _answer_norm(text: str) -> str:
    return " ".join(re.sub(r"[`'\",;]", " ", text.lower()).split())


def check(key: str, lesson_id: str, answer: str) -> tuple[bool, str]:
    lesson = next(item for item in _lessons(key) if item["id"] == lesson_id)
    ok = _answer_norm(answer) in [_answer_norm(a) for a in lesson["accept"]]
    data = _data()
    if data["enabled"] and _norm(key) not in data["blocked"]:
        entry = _topic(data, key)
        if ok:
            if lesson_id not in entry["done"]:
                entry["done"].append(lesson_id)
        else:
            entry["wrong"][lesson_id] = entry["wrong"].get(lesson_id, 0) + 1
        entry["updated"] = round(time.time())
        _save(data)
    if ok:
        return True, "Esatto."
    return False, "Non ancora. Suggerimento: " + lesson["hint"]
