"""Turn a screen-oriented POS menu into one that matches how people talk."""
import json
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class Item:
    plu: str
    price_cents: int
    available: bool
    modifiers: tuple


@dataclass(frozen=True)
class Phrase:
    """One way a caller can ask for an item, and how we say it back."""
    words: tuple
    plu: str
    say: str
    speak: str  # phonetic spelling for text-to-speech


class Menu:
    def __init__(self, pos, voice=None):
        self.hours = pos["hours"]
        self.items, self.phrases = {}, []
        self.modifier_prices = {k: m["price_cents"] for k, m in pos["modifiers"].items()}
        self.modifier_words = {m["name"].lower(): k for k, m in pos["modifiers"].items()}
        for category in pos["categories"]:
            for raw in category["items"]:
                plu = raw["plu"]
                self.items[plu] = Item(plu, raw["price_cents"], raw["available"],
                                       tuple(category["modifiers"]))
                if voice is None:
                    name = raw["name"].lower()
                    self.phrases.append(Phrase(tuple(name.split()), plu, name, name))
                    continue
                for entry in voice["items"][plu]:
                    for heard in entry["heard_as"]:
                        self.phrases.append(Phrase(tuple(heard.split()), plu, entry["say"],
                                                   entry.get("speak", entry["say"])))
        if voice:
            self.modifier_words = {w: k for k, ws in voice["modifiers"].items() for w in ws}
        # Longest first, so "mac and cheese" wins over the modifier "cheese".
        self.phrases.sort(key=lambda p: -len(p.words))

    @classmethod
    def load(cls, voice_menu=True):
        pos = json.loads((DATA / "pos_menu.json").read_text())
        voice = json.loads((DATA / "voice_menu.json").read_text()) if voice_menu else None
        return cls(pos, voice)
