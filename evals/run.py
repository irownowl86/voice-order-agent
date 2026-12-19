"""Score the agent: python -m evals.run dev|test [--failures]"""
import json
import sys
from pathlib import Path

from order_agent.agent import Agent
from order_agent.menu import Menu

SETUPS = {
    "Register names, top transcript only": dict(voice=False, alternatives=False, fuzzy=False),
    "+ voice menu": dict(voice=True, alternatives=False, fuzzy=False),
    "+ fuzzy matching": dict(voice=True, alternatives=False, fuzzy=True),
    "+ alternative transcripts (full agent)": dict(voice=True, alternatives=True, fuzzy=True),
}


def cart_of(agent):
    return sorted(" ".join([str(l.qty), l.plu] + sorted(f"{how}:{m}" for m, how in l.mods))
                  for l in agent.cart)


def run_case(case, setup):
    agent = Agent(Menu.load(setup["voice"]), setup["alternatives"], setup["fuzzy"])
    for turn in case["turns"]:
        reply = agent.hear(turn)
    want = sorted(" ".join(c.split()[:2] + sorted(c.split()[2:])) for c in case["cart"])
    got = cart_of(agent)
    passed = (got == want and bool(agent.escalated) == case["escalate"]
              and case.get("must_say", "") in reply.text)
    return passed, got, reply.text


def score(split, setup):
    path = Path(__file__).parent / f"{split}.jsonl"
    cases = [json.loads(line) for line in path.read_text().splitlines()]
    return [(case, *run_case(case, setup)) for case in cases]


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    for name, setup in SETUPS.items():
        results = score(split, setup)
        passed = sum(r[1] for r in results)
        print(f"{name:<42}{passed}/{len(results)}  {passed / len(results):.0%}")
    if "--failures" in sys.argv:
        for case, ok, got, said in results:
            if not ok:
                print(f"\n{case['id']} ({case['note']}): {case['turns']}"
                      f"\n  wanted {case['cart']} escalate={case['escalate']}\n  got    {got}: {said}")
