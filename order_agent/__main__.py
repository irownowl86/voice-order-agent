"""Chat with the agent: python -m order_agent"""
import json

from .agent import Agent

agent = Agent()
print("Agent: Thanks for calling Juniper Street Pizza! What can I get you? (Ctrl-D to hang up)")
while not agent.escalated:
    try:
        said = input("You:   ")
    except EOFError:
        break
    print("Agent:", agent.hear(said).text)
print("\nSent to POS:", json.dumps(agent.to_pos(), indent=2))
