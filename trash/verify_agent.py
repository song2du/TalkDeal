import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

# Force unload module if it exists (though this is a fresh script run)
if "logic.negotiationarena.agents.kanana" in sys.modules:
    del sys.modules["logic.negotiationarena.agents.kanana"]

from logic.negotiationarena.agents.kanana import KananaAgent

print("Imported KananaAgent")
print(f"File: {sys.modules['logic.negotiationarena.agents.kanana'].__file__}")

try:
    print("Initializing Agent...")
    agent = KananaAgent(agent_name="Player RED")
    print("Agent Initialized Successfully")
    print(f"Agent Model: {agent.model}")
    print(f"Client BaseURL: {agent.client.base_url}")
except Exception as e:
    print(f"Agent Init Failed: {e}")
