import copy
from openai import OpenAI
import os

import os
import random
from logic.negotiationarena.agents.agents import Agent
import time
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

        self.api_key = os.environ.get("KANANA_API") 
        self.base_url = os.environ.get("KANANA_BASE_URL")

        self.model = model
        self.conversation = []
        self.prompt_entity_initializer = "system"

        self.seed = (
            int(self.run_epoch_time_ms) + random.randint(0, 2**16)
            if seed is None
            else seed
        )

        self.client = OpenAI(base_url=self.base_url,
                             api_key=f"{self.api_key}")
        
        if model is None:
            try:
                model_list = self.client.models.list()
                self.model = model_list.data[0].id
                # print(f"[{agent_name}] Connected to Kanana Model: {self.model}")
            except Exception as e:
                print(f"Error fetching model list: {e}")
                self.model = "kanana-1.5-32.5b-instruct" 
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
            if k == "client" and not isinstance(v, str):
                v = OpenAI(base_url=self.base_url, api_key=f"{self.api_key}")
            else:
                v = deepcopy(v, memo)
            setattr(result, k, deepcopy(v, memo))
        return result

    def chat(self):
        try:
            chat = self.client.chat.completions.create(
                model=self.model,
                messages=self.conversation,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                seed=self.seed,
            )

            return chat.choices[0].message.content
        except Exception as e:
            print(f"Error during chat completion: {e}")
            return "Error: Failed to generate response."

    def update_conversation_tracking(self, role, message):
        self.conversation.append({"role": role, "content": message})


class SelfCheckingChatGPTAgent(KananaAgent, SelfCheckingAgent):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
