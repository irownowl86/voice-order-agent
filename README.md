# Voice order agent

A small restaurant-ordering agent that turns messy phone transcripts into a clean order, plus an evaluation that shows where it works and where it fails.

I worked on production voice-ordering AI for restaurants. This project explores, from scratch and at small scale, the problems that come up in that kind of system. The restaurant, menu and calls are invented. No employer code or data is used.

```
You:   one supreme pizza and a horchata
Agent: I added 1 supreme pizza, 1 horchata. Anything else?
You:   make it two
Agent: I changed that to 2 horchata. Anything else?
You:   that is all
Agent: So that's 1 supreme pizza, 2 horchata. Your total is $24.97.
```

## Try it

Needs Python 3.10 or newer. There is nothing to install.

```
python -m order_agent                         # chat with the agent
python -m evals.run test --failures           # score it and list the misses
python -m unittest discover -s tests -t .     # run the tests
```

## How it works

1. **Voice menu** (`menu.py`). Register menus are built for screens ("PZA WORKS"). A second layer maps how people talk ("supreme", "the works", "pizza with everything") to the same register code.
2. **Choosing a transcript** (`agent.py`). Speech-to-text often returns several guesses. The agent weighs each guess's confidence against how much of it makes sense on this menu, so "two pepperoni pizzas" can beat "two leopard knee pizzas".
3. **Understanding** (`understand.py`). Rules reduce each turn to an intent, items, quantities and changes. The cart supplies context for "make it two" or "one more".
4. **Reading it back.** The agent repeats the caller's own word. Ask for a supreme and you hear "supreme", even though the kitchen gets the same item as a works pizza. Text for speech can use a phonetic spelling.
5. **Handing off.** Requests for a person, upset callers, prank-sized orders and three misses in a row go to a human.

## Results

A case passes only if the final order, the hand-off decision and any required wording are all correct. I tuned on the development cases and scored the held-out cases once.

| Setup | Development (21) | Held-out (25) |
|---|---|---|
| Register names, top transcript only | 29% | 16% |
| + voice menu | 81% | 48% |
| + fuzzy matching | 90% | 72% |
| + alternative transcripts (full agent) | 100% | **80%** |

The gap between 100% and 80% is the point of holding cases back: the development score alone would have been misleading.

### What it still gets wrong

| Caller says | What happens |
|---|---|
| "extra mushrooms on a cheese pizza" | Loses the mushrooms, because it only looks for changes after the item |
| "change that to a pepperoni pizza" | Adds the new pizza but keeps the old one |
| "wow great job, wrong again" | Misses the sarcasm and does not hand off |
| "one hundred pepperoni pizzas" | Hears one pizza, because it only knows number words up to twelve |
| "not the wings, the nachos" | Adds both |

The second and last are the most serious, because the caller would be charged for food they did not want.

## Limits

- It works on text. There is no audio, speech-to-text or phone connection.
- Understanding is rule-based, not a language model. That makes it free, repeatable and easy to debug, but weak on phrasing it has not seen.
- The cases are few and hand-written, so the percentages show direction, not real-world accuracy.

## Next steps

- Swap the rules in `understand.py` for a language model and compare it on the same cases, including cost and delay.
- Fix the failures above, then write new held-out cases.

Built with the help of Claude, an AI coding assistant.
