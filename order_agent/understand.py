"""Reduce a transcript to an intent plus menu entities."""
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

NUMBERS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
NUMBERS.update(a=1, an=1, couple=2, dozen=12)
FILLER = set("""i i'd i'll id like want can could get have take may we me us please um uh a an the of
for to and also with some just let's lets hi hey hello yeah yes ok okay then order add plus
thanks thank you that's thats it all actually make that one do is be my on no extra without
remove cancel off""".split())

HUMAN = re.compile(r"\b(human|real person|representative|manager|operator|talk to (someone|somebody))\b")
UPSET = re.compile(r"\b(ridiculous|terrible|frustrat\w+|useless|keep getting (it|this) wrong)\b")
REMOVE = re.compile(r"\b(remove|cancel|take off|don't want|do not want|get rid of)\b")
CHANGE_QTY = re.compile(r"\bmake (?:that|it) (\w+)\b")
ANOTHER = re.compile(r"\b(another one|one more)\b")
HOURS = re.compile(r"\b(hours|open|close)\b")
PRICE = re.compile(r"\b(how much|price|cost)\b")
HAVE = re.compile(r"\b(do you (have|sell)|is there)\b")
DONE = re.compile(r"\b(that's (all|it)|that is all|i'm done|nothing else)\b")


@dataclass
class Line:
    plu: str
    say: str
    speak: str
    qty: int = 1
    mods: list = field(default_factory=list)  # [(modifier id, "no" | "extra")]


@dataclass
class Parse:
    intent: str
    lines: list
    coverage: float  # share of meaningful words that we could explain
    qty: int = 0


def tokenize(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def to_number(word):
    return int(word) if word.isdigit() else NUMBERS.get(word)


def similar(a, b):
    return SequenceMatcher(None, " ".join(a), " ".join(b)).ratio()


def find_items(tokens, menu, fuzzy):
    """Return [(start, end, phrase)], longest phrases first, never overlapping."""
    found, used = [], set()
    for cutoff in ([1.0, 0.84] if fuzzy else [1.0]):
        for phrase in menu.phrases:
            n = len(phrase.words)
            for i in range(len(tokens) - n + 1):
                span = set(range(i, i + n))
                if span & used or similar(tokens[i:i + n], phrase.words) < cutoff:
                    continue
                found.append((i, i + n, phrase))
                used |= span
    return sorted(found, key=lambda f: f[0]), used


def quantity_before(tokens, start, floor):
    """Read "two", "a couple of" or "a dozen" in the few words before an item."""
    for i in range(start - 1, max(floor, start - 4) - 1, -1):
        n = to_number(tokens[i])
        if n is not None:
            return n, {i}
    return 1, set()


def parse(text, menu, fuzzy=True):
    text = text.lower()
    tokens = tokenize(text)
    found, used = find_items(tokens, menu, fuzzy)
    lines = []
    for k, (start, end, phrase) in enumerate(found):
        floor = found[k - 1][1] if k else 0
        stop = found[k + 1][0] if k + 1 < len(found) else len(tokens)
        qty, qty_at = quantity_before(tokens, start, floor)
        used |= qty_at
        line = Line(phrase.plu, phrase.say, phrase.speak, qty)
        mode = "extra"
        for i in range(end, stop):
            if tokens[i] in ("no", "without", "hold"):
                mode = "no"
            elif tokens[i] in ("extra", "with", "add"):
                mode = "extra"
            mod = menu.modifier_words.get(tokens[i])
            if mod in menu.items[phrase.plu].modifiers:
                line.mods.append((mod, mode))
                used.add(i)
        lines.append(line)

    meaningful = [i for i, t in enumerate(tokens) if i in used or t not in FILLER]
    coverage = len([i for i in meaningful if i in used]) / len(meaningful) if meaningful else 0.0
    change = CHANGE_QTY.search(text)
    new_qty = to_number(change.group(1)) if change else None

    if HUMAN.search(text) or UPSET.search(text):
        return Parse("escalate", [], 1.0)
    if PRICE.search(text) or HAVE.search(text):
        return Parse("ask_item", lines, coverage)
    if HOURS.search(text) and not lines:
        return Parse("ask_hours", [], 1.0)
    if REMOVE.search(text) and lines:
        return Parse("remove", lines, coverage)
    if lines:
        return Parse("add", lines, coverage)
    if new_qty:
        return Parse("change_qty", [], 1.0, new_qty)
    if ANOTHER.search(text):
        return Parse("another", [], 1.0)
    if DONE.search(text):
        return Parse("done", [], 1.0)
    return Parse("unknown", [], 0.0)
