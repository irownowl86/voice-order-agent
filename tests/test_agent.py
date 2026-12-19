import unittest

from evals.run import SETUPS, score
from order_agent.agent import Agent


class AgentTest(unittest.TestCase):
    def test_readback_uses_callers_word_but_same_pos_item(self):
        a, b = Agent(), Agent()
        self.assertIn("supreme", a.hear("a supreme pizza").text)
        self.assertIn("works", b.hear("a works pizza").text)
        self.assertEqual(a.to_pos(), b.to_pos())

    def test_speech_is_phonetic_but_text_is_not(self):
        reply = Agent().hear("a horchata")
        self.assertIn("or-CHAH-tah", reply.speech)
        self.assertIn("horchata", reply.text)

    def test_total_includes_paid_extras_only(self):
        agent = Agent()
        agent.hear("two cheese pizzas no onions extra mushrooms")
        self.assertEqual(agent.to_pos()["total_cents"], 2 * (1199 + 125))

    def test_nothing_is_added_after_escalation(self):
        agent = Agent()
        agent.hear("let me talk to a manager")
        agent.hear("a cheese pizza")
        self.assertEqual(agent.cart, [])

    def test_development_cases_all_pass(self):
        full = list(SETUPS.values())[-1]
        failed = [r[0]["id"] for r in score("dev", full) if not r[1]]
        self.assertEqual(failed, [])


if __name__ == "__main__":
    unittest.main()
