from logic.negotiationarena.agents.agents import Agent

class ClaudeAgent(Agent):
    def __init__(self, agent_name, model="claude-2.1", temperature=0.7, max_tokens=400, seed=None):
        super().__init__(agent_name)
        self.model = model
        
    def init_agent(self, system_prompt, role):
        pass

    def chat(self):
        return "I am a stub Claude Agent."
