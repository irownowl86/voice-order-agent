"""Keep the cart, choose between transcripts, and decide what to say."""
from dataclasses import dataclass

from .menu import Menu
from .understand import parse

MAX_QTY = 20       # larger orders go to a person: usually a prank or catering
MAX_MISSES = 3     # consecutive turns we failed to understand


@dataclass
class Reply:
    text: str       # what the caller is told
    speech: str     # the same, spelled for text-to-speech


class Agent:
    def __init__(self, menu=None, use_alternatives=True, fuzzy=True):
        self.menu = menu or Menu.load()
        self.use_alternatives, self.fuzzy = use_alternatives, fuzzy
        self.cart, self.misses, self.escalated = [], 0, None

    def understand(self, hypotheses):
        """Pick the transcript that best balances audio confidence and menu fit."""
        ranked = sorted(hypotheses, key=lambda h: -h["confidence"])
        if not self.use_alternatives:
            ranked = ranked[:1]
        options = [(h["confidence"] + 0.5 * p.coverage, p) for h in ranked
                   for p in [parse(h["text"], self.menu, self.fuzzy)]]
        return max(options, key=lambda o: o[0])[1]

    def hear(self, said):
        """Handle one caller turn: a string, or a list of {text, confidence}."""
        if self.escalated:
            return self._reply("Transferring you to a team member.")
        if isinstance(said, str):
            said = [{"text": said, "confidence": 1.0}]
        p = self.understand(said)
        self.misses = self.misses + 1 if p.intent == "unknown" else 0
        if p.intent == "escalate":
            return self._escalate("caller asked or was upset")
        if self.misses >= MAX_MISSES:
            return self._escalate("repeated misunderstanding")
        if max([line.qty for line in p.lines] + [p.qty]) > MAX_QTY:
            return self._escalate("unusually large quantity")
        return getattr(self, "_on_" + p.intent)(p)

    def _on_add(self, p):
        ok = [l for l in p.lines if self.menu.items[l.plu].available and l.qty > 0]
        out = [l for l in p.lines if not self.menu.items[l.plu].available]
        self.cart += ok
        parts = []
        if ok:
            parts.append(("I added ", ok, ". Anything else?"))
        if out:
            parts.append(("Sorry, we're out of ", out, " today."))
        return self._say(parts)

    def _on_remove(self, p):
        plus = {l.plu for l in p.lines}
        gone = [l for l in self.cart if l.plu in plus]
        self.cart = [l for l in self.cart if l.plu not in plus]
        if not gone:
            return self._reply("That isn't in your order. Anything else?")
        return self._say([("I removed ", gone, ". Anything else?")])

    def _on_change_qty(self, p):
        if not self.cart:
            return self._reply("What would you like to order?")
        self.cart[-1].qty = p.qty
        return self._say([("I changed that to ", self.cart[-1:], ". Anything else?")])

    def _on_another(self, p):
        if not self.cart:
            return self._reply("What would you like to order?")
        self.cart[-1].qty += 1
        return self._say([("That's now ", self.cart[-1:], ". Anything else?")])

    def _on_ask_item(self, p):
        if not p.lines:
            return self._reply("I don't see that on our menu.")
        line = p.lines[0]
        item = self.menu.items[line.plu]
        status = f" is ${item.price_cents / 100:.2f}." if item.available else " is sold out today."
        return Reply("The " + line.say + status, "The " + line.speak + status)

    def _on_ask_hours(self, p):
        return self._reply(f"We're open {self.menu.hours}.")

    def _on_done(self, p):
        if not self.cart:
            return self._reply("Your order is empty. What would you like?")
        return self._say([("So that's ", self.cart, f". Your total is ${self.total() / 100:.2f}.")])

    def _on_unknown(self, p):
        return self._reply("Sorry, I missed that. What would you like to order?")

    def _escalate(self, reason):
        self.escalated = reason
        return self._reply("Let me get a team member to help you.")

    def _reply(self, text):
        return Reply(text, text)

    def _say(self, parts):
        def describe(lines, attr):
            names = {k: w for w, k in self.menu.modifier_words.items()}
            return ", ".join(" ".join([str(l.qty), getattr(l, attr)]
                                      + [f"{how} {names[m]}" for m, how in l.mods]) for l in lines)
        return Reply(*[" ".join(a + describe(ls, attr) + z for a, ls, z in parts)
                       for attr in ("say", "speak")])

    def total(self):
        return sum(l.qty * (self.menu.items[l.plu].price_cents + sum(
            self.menu.modifier_prices[m] for m, how in l.mods if how == "extra")) for l in self.cart)

    def to_pos(self):
        """Convert the cart back to the codes that the POS expects."""
        return {"total_cents": self.total(), "lines": [
            {"plu": l.plu, "qty": l.qty, "modifiers": [{"id": m, "action": how} for m, how in l.mods]}
            for l in self.cart]}
