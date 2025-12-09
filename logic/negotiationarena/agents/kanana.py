import copy
import os
import requests
import json
import random
import time
from logic.negotiationarena.agents.agents import Agent
from logic.negotiationarena.constants import AGENT_TWO, AGENT_ONE
from logic.negotiationarena.agents.agent_behaviours import SelfCheckingAgent
from copy import deepcopy


class KananaAgent(Agent):
    def __init__(
        self,
        agent_name: str,
        model=None,
        temperature=0.7,
        max_tokens=400,
        seed=None,
    ):
        super().__init__(agent_name)
        self.run_epoch_time_ms = str(round(time.time() * 1000))

        print(f"[DEBUG] KananaAgent init. Env KANANA_API type: {type(os.environ.get('KANANA_API'))}")
        print(f"[DEBUG] KananaAgent init. Env KANANA_BASE_URL: {os.environ.get('KANANA_BASE_URL')}")

        self.api_key = os.environ.get("KANANA_API")
        self.base_url = os.environ.get("KANANA_BASE_URL")

        if not self.api_key:
            print("[DEBUG] KANANA_API not found in env, using hardcoded fallback.")
            self.api_key = "***REMOVED***"
        
        if not self.base_url:
            print("[DEBUG] KANANA_BASE_URL not found in env, using hardcoded fallback.")
            self.base_url = "***REMOVED***"

        # Ensure base_url doesn't end with / if we append /chat/completions (usually /v1 is included, checking that)
        # The provided base_url ends with /v1, so we need to append /chat/completions
        if self.base_url.endswith("/"):
            self.base_url = self.base_url[:-1]
            
        self.chat_endpoint = f"{self.base_url}/chat/completions"

        self.model = model
        self.conversation = []
        self.prompt_entity_initializer = "system"

        self.seed = (
            int(self.run_epoch_time_ms) + random.randint(0, 2**16)
            if seed is None
            else seed
        )

        print(f"[DEBUG] Initializing KananaAgent with Endpoint: {self.chat_endpoint}")
        
        if model is None:
            # Try to list models or just default
             self.model = "kanana-2-30b-a3b-instruct"
        else:
            self.model = model

        self.temperature = temperature
        self.max_tokens = max_tokens

    def init_agent(self, system_prompt, role):
        if AGENT_ONE in self.agent_name:
            # we use the user role to tell the assistant that it has to start.
            self.update_conversation_tracking(
                self.prompt_entity_initializer, system_prompt
            )
            self.update_conversation_tracking("user", role)
        elif AGENT_TWO in self.agent_name:
            system_prompt = system_prompt + role
            self.update_conversation_tracking(
                self.prompt_entity_initializer, system_prompt
            )
        else:
            raise "No Player 1 or Player 2 in role"

    def __deepcopy__(self, memo):
        """
        Deepcopy is needed because we cannot pickle the llama object.
        :param memo:
        :return:
        """
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            setattr(result, k, deepcopy(v, memo))
        return result

    def chat(self):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": self.conversation,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "seed": self.seed
        }
        
        try:
            response = requests.post(self.chat_endpoint, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            return data['choices'][0]['message']['content']
        except Exception as e:
            print(f"Error during chat completion: {e}")
            if 'response' in locals() and hasattr(response, 'text'):
                print(f"Response text: {response.text}")
            return "Error: Failed to generate response."

    def update_conversation_tracking(self, role, message):
        self.conversation.append({"role": role, "content": message})


class SelfCheckingChatGPTAgent(KananaAgent, SelfCheckingAgent):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
