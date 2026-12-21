"""The tutor: one conversation layer over what the companion already has.

It classifies a request with rules (no language model picks a language model), resolves what "this" refers to
only when a real referent exists, answers locally whenever it honestly can (level 1), and otherwise prepares a
provider request that the person can see before anything leaves the computer (level 2). It builds on
`instant_access` (context, request categories, the `agent.claude` action) and `companion_exchange` (providers,
work packages); the graphics never import it.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from . import companion_core as core
from . import companion_exchange as exchange
from . import companion_learning as learning

# ---- intent --------------------------------------------------------------------------------------------------

_RULES = [
    ("second_opinion", r"\b(second opinion|seconda opinione|secondo parere|fallo rivedere|fammi un controllo|controlla (il )?risultato)\b"),
    ("teach", r"\b(voglio imparare|imparare|insegnami|insegna|voglio studiare|studiare|lezione|corso|da zero|teach me|learn)\b"),
    ("build", r"\b(costruisc\w*|costruire|voglio (fare|creare|realizzare|sviluppare)|crea(mi)? (un|una|il|la)|sviluppa\w*|implementa\w*|build|aggiungi (una |un )?(funzione|feature|pagina)|facciamo (un|una))\b"),
    ("think", r"\b(che ne pensi|critic\w+|alternativ\w+|rischi|pro e contro|è una buona idea|ha senso|ragioniamo|think|"
              r"aiutami a (decidere|scegliere)|scegliere tra|decidere tra|confronta\w*|meglio \S+ o \S+|compare|"
              r"which is better|should i)\b"),
    ("guide", r"\b(come (faccio|si fa|posso|devo)|guidami|passo passo|step by step|how do i|come installo|come configuro)\b"),
    ("explain", r"\b(spiega\w*|cosa (significa|vuol dire|fa|sono|è)|perché|come funziona|explain|what does|what is|mi aiuti a capire|non capisco|capire)\b"),
]
_CONTINUE = re.compile(r"\b(continu\w*|riprend\w*|resume|andiamo avanti|prossima lezione|next lesson)\b", re.I)
_DEICTIC = re.compile(r"\b(questo|questa|questi|queste|quello|quella|this|that|it)\b", re.I)
_ACTIVITY = re.compile(r"\b(cosa stanno facendo|che cosa stanno facendo|cosa fanno le ai|cosa sta facendo (claude|codex)|what are the (ais|agents) doing)\b", re.I)


def classify(text: str) -> str:
    """One of: second_opinion teach build think guide explain activity general. Rules only."""
    clean = " ".join(text.split())
    if _ACTIVITY.search(clean):
        return "activity"
    for kind, pattern in _RULES:
        if re.search(pattern, clean, re.I):
            return kind
    return "general"


# ---- what "this" means ------------------------------------------------------------------------------------------

_LOOKS_LIKE_CODE = re.compile(r"(Traceback|Error:|Exception|^\s*(def|class|import|from|if|for)\b|[{};]\s*$|=>|->)", re.M)


def inline_material(text: str) -> str | None:
    """Material the person typed or pasted after a colon or on later lines (data, never instructions)."""
    if "\n" in text.strip():
        head, _, rest = text.strip().partition("\n")
        if len(rest.strip()) >= 12:
            return rest.strip()
    if ":" in text:
        head, _, rest = text.partition(":")
        if len(rest.strip()) >= 12 and (_LOOKS_LIKE_CODE.search(rest) or len(rest.strip()) >= 40):
            return rest.strip()
    return None


def resolve(text: str, root: Path, app: dict | None = None, want_clipboard: bool = False) -> dict:
    """{referent: Untrusted|None, source, question}. Asks ONE precise question when a deictic request has no referent."""
    from . import instant_access as access
    material = inline_material(text)
    if material:
        return {"referent": core.Untrusted("typed in the request", material[:4000]), "source": "scritto nella richiesta", "question": None}
    if not _DEICTIC.search(text):
        return {"referent": None, "source": None, "question": None}
    ctx = access.gather(root, app=app, want_clipboard=want_clipboard)
    selected = ctx.get("selected", {}).get("value")
    if isinstance(selected, core.Untrusted):
        return {"referent": selected, "source": ctx["selected"]["source"], "question": None}
    why = ctx.get("selected", {}).get("source")
    if not core.config()["clipboard"]:
        ask = ("Cosa devo spiegare? Incolla qui il testo o l'errore (dopo i due punti), oppure abilita la lettura degli appunti "
               "con `relay companion option clipboard true`, copia il testo e riprova con --clipboard.")
    else:
        ask = "Cosa devo spiegare? Incolla qui il testo o l'errore, oppure copia il testo e riprova con --clipboard."
    return {"referent": None, "source": why, "question": ask}


# ---- level 1: local knowledge ------------------------------------------------------------------------------------

_ERRORS = [
    (r"ModuleNotFoundError: No module named '([\w.]+)'", "Python non trova il modulo «{0}»: non è installato in questo ambiente, oppure stai usando un altro Python.",
     "Controlla con `python -m pip show {0}`; se manca, `python -m pip install {0}` (usa lo stesso `python` con cui lanci il programma)."),
    (r"NameError: name '(\w+)' is not defined", "Stai usando il nome «{0}» ma non è mai stato creato prima di quel punto.",
     "Cerca dove dovrebbe essere definito: forse un errore di battitura (maiuscole comprese) o un assegnamento che viene dopo."),
    (r"IndentationError", "Python usa gli spazi all'inizio riga per capire i blocchi, e qui non tornano.",
     "Usa sempre 4 spazi per livello e non mescolare tab e spazi; guarda la riga indicata e quella sopra."),
    (r"SyntaxError", "La riga indicata non è scritta in modo che Python possa leggerla.",
     "Controlla parentesi aperte e mai chiuse, due punti dopo if/for/def, virgolette non chiuse; spesso l'errore è sulla riga PRIMA."),
    (r"ZeroDivisionError", "Hai diviso per zero.", "Controlla il valore del divisore prima della divisione e gestisci il caso zero."),
    (r"KeyError: (.+)", "Hai cercato in un dizionario la chiave {0}, che non c'è.",
     "Controlla le chiavi con `print(d.keys())` oppure usa `d.get(chiave)` se l'assenza è normale."),
    (r"IndexError", "Hai chiesto un elemento di una lista in una posizione che non esiste.",
     "Ricorda che si parte da 0: una lista di 3 elementi ha le posizioni 0, 1, 2. Confronta con `len(lista)`."),
    (r"FileNotFoundError.*?'([^']+)'", "Python non trova il file «{0}».",
     "Verifica il percorso e la cartella da cui lanci il programma (`import os; print(os.getcwd())`)."),
    (r"TypeError: (.+)", "Hai usato insieme valori di tipi che non vanno d'accordo, o chiamato qualcosa nel modo sbagliato: «{0}».",
     "Stampa i tipi con `print(type(x))` sui valori coinvolti e confronta con ciò che l'operazione si aspetta."),
    (r"AttributeError: (.+)", "L'oggetto non ha quello che hai chiesto: «{0}».",
     "Controlla di che tipo è davvero l'oggetto (`print(type(x))`) e cosa offre (`dir(x)`)."),
    (r"PermissionError", "Il sistema non ti lascia usare quel file o quella cartella.", "Verifica che non sia aperto in un altro programma e che tu abbia i permessi."),
]


def explain_error(text: str) -> dict | None:
    """A known Python error explained from the text alone. None if it is not one of the few the tutor knows."""
    for pattern, meaning, check in _ERRORS:
        found = re.search(pattern, text)
        if found:
            groups = found.groups()
            return {"what": meaning.format(*groups) if groups else meaning, "verify": check.format(*groups) if groups else check,
                    "kind": found.group(0).split(":")[0][:60]}
    return None


def teach_local(topic_key: str, goal: str, resume: bool = False) -> dict:
    level = "principiante" if re.search(r"da zero|principiante|beginner", goal, re.I) else None
    if resume:  # "continuiamo con python" is not a new goal: keep the one the person gave
        learning.record_topic(topic_key)
    else:
        learning.record_topic(topic_key, goal=goal[:200], level=level)
    done, nxt = learning.progress(topic_key)
    recap = learning.recap(topic_key)
    if nxt is None:
        return {"text": (recap or "") + " Se vuoi ripassare un punto, chiedimi di spiegarlo.", "next": None}
    learning.mark_asked(topic_key, nxt["id"])
    body = learning.lesson_text(topic_key, nxt)
    note = "" if learning.enabled() else "\n(La memoria didattica è spenta: non ricorderò a che punto siamo.)"
    return {"text": ((recap + "\n\n") if recap else "") + body + note,
            "next": f"Rispondi con: relay companion tutor answer {topic_key} \"la tua risposta\""}


def answer_lesson(topic_key: str, answer: str) -> dict:
    if topic_key not in learning.COURSES:
        return {"ok": False, "text": "Non conosco quel corso. Quelli integrati: " + ", ".join(learning.COURSES)}
    lesson_id = learning.asked(topic_key)
    if not lesson_id:
        return {"ok": False, "text": "Non ho una domanda in sospeso per questo corso. Chiedimi di continuare la lezione."}
    ok, message = learning.check(topic_key, lesson_id, answer)
    if not ok:
        return {"ok": False, "text": message}
    _, nxt = learning.progress(topic_key)
    if nxt:
        learning.mark_asked(topic_key, nxt["id"])
        return {"ok": True, "text": message + "\n\n" + learning.lesson_text(topic_key, nxt)}
    return {"ok": True, "text": message + " Hai finito il corso."}


# ---- providers (transparent routing) ---------------------------------------------------------------------------------

def _builtin() -> dict:
    cfg = core.config()
    on = cfg["ai_provider"] == "claude"
    found = shutil.which("claude") is not None
    reason = "l'opzione ai_provider è spenta (relay companion option ai_provider claude)" if not on else "il comando `claude` non è stato trovato"
    return {"claude": {"caps": ["general_qa", "explain", "teach", "review"], "local": False, "enabled": True,
                       "ready": on and found, "off_reason": reason}}


def decide_provider(kind: str, override: str | None = None) -> dict:
    needs = exchange.NEEDS.get(kind, {"general_qa"})
    name, why = exchange.choose(needs, override, extra=_builtin())
    return {"provider": name, "why": why, "needs": sorted(needs)}


def leaves_computer(name: str | None) -> bool | None:
    if name is None:
        return None
    spec = exchange.providers().get(name) or _builtin().get(name) or {}
    return not spec.get("local", False)


def offline_capabilities() -> list[str]:
    """What still works with no provider at all: stated, because it is also what the interface shows."""
    return ["lezioni e verifiche del corso integrato", "memoria didattica (vedere, correggere, cancellare)",
            "spiegazione degli errori Python più comuni", "stato del progetto, compiti e ultimo punto di lavoro",
            "preparazione e anteprima di pacchetti di lavoro", "spiegazione di risultati già ricevuti"]


# ---- activity: only what was observed -------------------------------------------------------------------------------

def explain_activity(root: Path) -> dict:
    from .coord import Coord
    coord = Coord(Path(root))
    if not coord.exists():
        return {"text": "Non vedo nessuna attività coordinata in questo progetto: nessun agente ha mai dichiarato di lavorarci con Relay.", "sessions": []}
    rows = []
    for s in coord.sessions():
        rows.append({"provider": s.provider, "status": coord.observed(s), "reported": s.status, "task": s.current_task,
                     "last_event": s.last_event, "last_seen": s.last_seen_at.isoformat(timespec="seconds"), "simulated": s.simulated})
    if not rows:
        return {"text": "Nessun agente risulta attivo o recente in questo progetto.", "sessions": []}
    lines = []
    for r in rows:
        said = f"{r['provider']}: stato {r['status']}"
        if r["status"] != r["reported"]:
            said += f" (aveva dichiarato «{r['reported']}», ma non si fa sentire da un po')"
        if r["task"]:
            said += f", compito dichiarato: {r['task']}"
        lines.append(said)
    lines.append("Questo è ciò che gli agenti hanno dichiarato a Relay, non ciò che Relay ha visto fare dentro i loro strumenti.")
    return {"text": "\n".join(lines), "sessions": rows}


# ---- the conversation manager ---------------------------------------------------------------------------------------------

_PROMPT_HEAD = {
    "explain": "Spiega in modo chiaro e progressivo, per una persona che sta imparando. Distingui fatti, interpretazioni e ipotesi.",
    "teach": "Insegna in modo progressivo: una piccola lezione, un esempio, una domanda di verifica. Non presumere conoscenze.",
    "guide": "Guida passo passo. Per ogni passo: cosa fare, perché, risultato atteso, come verificarlo.",
    "think": "Ragiona criticamente: punti deboli, alternative, rischi. Segnala dove il ragionamento è fragile.",
    "general": "Rispondi in modo diretto e dichiara cosa non sai.",
}


def respond(root: Path, text: str, provider: str | None = None, app: dict | None = None, want_clipboard: bool = False) -> dict:
    """One tutor turn. Returns a dict the CLI, the launcher or the mascot can show; it never sends anything itself."""
    root = Path(root).resolve()
    from . import instant_access as access
    clean = " ".join(text.split())
    course = learning.topic_for(clean)
    if (course and _CONTINUE.search(clean) and learning.enabled()
            and any(entry.get("topic") == course for entry in learning.show())):
        # "continuiamo con python" resumes a lesson already started, not the project (relay.resume)
        out0: dict[str, Any] = {"mode": "teach", "level": 1, "text": None, "question": None, "provider": None, "plan": None,
                                "package": None, "next": None, "offline": offline_capabilities()}
        out0.update(teach_local(course, clean, resume=True))
        return out0
    plain = access.categorize(clean) if provider is None else {"path": "none", "plan": None}
    if plain["path"] == "local":  # the existing rules keep priority: status, notes, resume, clipboard...
        return {"mode": "local_action", "level": 1, "plan": plain["plan"], "category": plain["category"], "text": None}
    kind = classify(clean)
    out: dict[str, Any] = {"mode": kind, "level": 1, "text": None, "question": None, "provider": None, "plan": None, "package": None,
           "next": None, "offline": offline_capabilities()}
    if kind == "general" and len(clean) <= 40 and (waiting := learning.pending()):
        said = answer_lesson(waiting[0], clean)  # a short reply right after a lesson question is its answer
        out.update(mode="lesson_answer", text=said["text"] + ("" if said["ok"] else "\n(Se non stavi rispondendo alla domanda, dimmi cosa vuoi fare.)"))
        return out
    if kind == "activity":
        out["text"] = explain_activity(root)["text"]
        return out
    topic = learning.topic_for(clean)
    if kind == "teach" and topic:
        out.update(teach_local(topic, clean))
        return out
    if kind in ("explain", "guide", "think", "general") or (kind == "teach" and not topic):
        found = resolve(clean, root, app=app, want_clipboard=want_clipboard)
        if found["question"] and kind == "explain":
            out["question"] = found["question"]
            out["text"] = found["question"]
            return out
        referent = found["referent"]
        if referent is not None and kind == "explain":
            local = explain_error(referent.text)
            if local:
                out["text"] = f"{local['what']}\nCome verificare: {local['verify']}\n(Spiegazione locale: nessun dato è uscito dal computer.)"
                out["referent"] = found["source"]
                return out
        choice = decide_provider(kind if kind != "teach" else "teach", provider)
        out["provider"] = {**choice, "leaves_computer": leaves_computer(choice["provider"])}
        if choice["provider"] is None:
            out["text"] = ("Non posso rispondere a questo da solo: " + choice["why"] + ". Resta disponibile in locale: "
                           + "; ".join(out["offline"]) + ".")
            if kind == "teach":
                learning.record_topic(re.sub(r"[^a-z0-9]+", "-", clean.lower())[:40] or "argomento", goal=clean[:200])
                out["text"] += " Ho annotato l'obiettivo nella tua memoria didattica (puoi cancellarlo)."
            return out
        out["level"] = 2
        out["data_sent"] = ["la tua richiesta (%d caratteri)" % len(clean)] + (
            [f"il materiale da {found['source']} ({len(referent.text)} caratteri)"] if referent is not None else [])
        if choice["provider"] == "claude":
            prompt = _PROMPT_HEAD[kind if kind in _PROMPT_HEAD else "general"] + "\n" + clean
            out["plan"] = [("agent.claude", {"prompt": prompt[:4000], "mode": "AI_REQUEST"})]
            out["tainted"] = referent is not None
            out["text"] = ("Posso farlo con claude (" + choice["why"] + "). Uscirebbe dal computer: " + "; ".join(out["data_sent"]) + ".")
        else:
            pkg = exchange.new_package(root, kind, clean, [("Richiesta", "scritta da te", clean)] + (
                [("Materiale", found["source"], referent.text)] if referent is not None else []))
            out["package"] = pkg["id"]
            out["text"] = exchange.preview(pkg, choice["provider"]) + f"\nPer inviarlo: relay companion tutor send {pkg['id']} --provider {choice['provider']}"
        return out
    if kind == "build":
        return _build(root, clean, provider, out)
    if kind == "second_opinion":
        out["text"] = ("Per una seconda opinione serve un risultato già ricevuto: usa `relay companion tutor second-opinion <id del risultato> "
                       "--provider NOME`. Posso mostrarti i risultati con `relay companion tutor results`.")
        return out
    out["text"] = "Non ho capito cosa vuoi fare. Dimmi se vuoi imparare, capire, costruire o ragionare su qualcosa."
    return out


_QUESTIONS = ["Chi lo userà, e per fare cosa?", "Quali sono i dati in ingresso e il risultato che deve produrre?",
              "Ci sono vincoli (linguaggio, tempo, strumenti, cose da non toccare)?", "Come capiremo che funziona? (un test, un esempio, un controllo a mano)"]


def _build(root: Path, text: str, provider: str | None, out: dict) -> dict:
    from . import instant_access as access
    ctx = access.gather(root)
    env = access.envelope(ctx)
    items = [("Idea", "scritta da te", text)] + ([("Contesto del progetto", "stato Relay (verificato)", env)] if env else [])
    pkg = exchange.new_package(root, "build", text, items, constraints=["Non modificare file fuori da questo progetto.",
                                                                       "Dichiara quali test hai davvero eseguito e quali no."])
    choice = decide_provider("build", provider)
    out["provider"] = {**choice, "leaves_computer": leaves_computer(choice["provider"])}
    out["package"] = pkg["id"]
    out["questions"] = _QUESTIONS
    lines = ["Idea ricevuta. Prima di costruire, queste domande rendono i requisiti verificabili:"] + ["  - " + q for q in _QUESTIONS]
    lines.append(exchange.preview(pkg, choice["provider"]))
    if choice["provider"] is None:
        lines.append("Nessun provider può eseguire il lavoro ora: " + choice["why"] + ". Il pacchetto resta pronto nella Work Exchange: " + f"relay work show {pkg['id']}.")
    else:
        lines.append(f"Provider scelto: {choice['provider']} ({choice['why']}). Non è stato inviato nulla. Per inviare (serve la tua approvazione): "
                     f"relay companion tutor send {pkg['id']} --provider {choice['provider']}")
    out["text"] = "\n".join(lines)
    return out
