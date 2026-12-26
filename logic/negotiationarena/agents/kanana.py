import os
import random
import time
from copy import deepcopy

import requests

from logic.negotiationarena.agents.agents import Agent
from logic.negotiationarena.constants import AGENT_ONE, AGENT_TWO

DEFAULT_MODEL = "kanana-2-30b-a3b-instruct"
REQUEST_TIMEOUT_SECONDS = 60


class KananaAgent(Agent):
    """Agent backed by Kakao's Kanana 2 through an OpenAI-compatible chat completions API.

    Reads the key from ``KANANA_API`` and the endpoint (ending in ``/v1``) from
    ``KANANA_BASE_URL``.
    """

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

        self.api_key = os.environ.get("KANANA_API")
        self.base_url = os.environ.get("KANANA_BASE_URL")
        if not self.api_key or not self.base_url:
            raise RuntimeError(
                "KANANA_API and KANANA_BASE_URL must be set. Copy .env.example to .env and fill them in."
            )
        self.chat_endpoint = f"{self.base_url.rstrip('/')}/chat/completions"

        self.model = model or DEFAULT_MODEL
        self.conversation = []
        self.prompt_entity_initializer = "system"
        self.seed = (
            int(self.run_epoch_time_ms) + random.randint(0, 2**16)
            if seed is None
            else seed
        )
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
            raise ValueError("No Player 1 or Player 2 in role")

    def __deepcopy__(self, memo):
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            setattr(result, k, deepcopy(v, memo))
        return result

    def get_state(self):
        # the state is written to the game log, so the API key is left out
        state = super().get_state()
        state.pop("api_key", None)
        return state

    def chat(self):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": self.conversation,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "seed": self.seed,
        }

        try:
            response = requests.post(
                self.chat_endpoint,
                headers=headers,
                json=payload,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except (requests.RequestException, KeyError, IndexError, ValueError) as e:
            raise RuntimeError(f"Kanana API request failed: {e}") from e

    def update_conversation_tracking(self, role, message):
        self.conversation.append({"role": role, "content": message})
