import torch
import os
import random
import time
from transformers import AutoTokenizer, AutoModelForCausalLM
from logic.negotiationarena.agents.agents import Agent
from logic.negotiationarena.constants import AGENT_TWO, AGENT_ONE
from logic.negotiationarena.agents.agent_behaviours import SelfCheckingAgent
from copy import deepcopy

# -------------------------------------------------
# 1. Kanana 모델 글로벌 로드 (메모리에 1회만)
# -------------------------------------------------
# 카카오가 Hugging Face에 공개한 모델 이름을 사용합니다.
MODEL_NAME = "kakaocorp/kanana-1.5-2.1b-instruct-2505" # (정확한 모델명은 확인 필요)

print(f"[KananaAgent] Loading {MODEL_NAME} model and tokenizer...")
try:
    KANANA_TOKENIZER = AutoTokenizer.from_pretrained(MODEL_NAME)
    KANANA_MODEL = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float16) # GPU 가정
    KANANA_MODEL.eval() # 추론 모드
    print("[KananaAgent] Kanana model loaded successfully.")
except Exception as e:
    print(f"[KananaAgent] CRITICAL ERROR: Could not load Kanana model. {e}")
    KANANA_TOKENIZER = None
    KANANA_MODEL = None

class KananaAgent(Agent):
    def __init__(
        self,
        agent_name: str,
        # model 파라미터는 Hugging Face ID를 받도록 유지하되, 실제 로드는 글로벌 인스턴스 사용
        model=MODEL_NAME, 
        temperature=0.7,
        max_tokens=400,
        seed=None,
    ):
        super().__init__(agent_name)
        self.run_epoch_time_ms = str(round(time.time() * 1000))
        
        # 🚨 [수정] OpenAI 클라이언트 대신 글로벌 Kanana 모델/토크나이저 참조
        self.model_name = model # (로그용)
        self.model = KANANA_MODEL
        self.tokenizer = KANANA_TOKENIZER
        self.device = self.model.device if self.model else "cpu"
        
        self.conversation = []
        self.prompt_entity_initializer = "system"
        self.seed = (
            int(self.run_epoch_time_ms) + random.randint(0, 2**16)
            if seed is None
            else seed
        )
        self.temperature = temperature
        self.max_tokens = max_tokens

    # -------------------------------------------------
    # [동일] init_agent는 ChatGPTAgent와 로직이 100% 동일합니다.
    # -------------------------------------------------
    def init_agent(self, system_prompt, role):
        if AGENT_ONE in self.agent_name:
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

    # -------------------------------------------------
    # 🚨 [매우 중요] __deepcopy__ 수정
    # transformers 모델과 토크나이저는 pickle/deepcopy가 불가능합니다.
    # ChatGPTAgent가 'client'를 처리한 것처럼, 'model'과 'tokenizer'를 처리합니다.
    # -------------------------------------------------
    def __deepcopy__(self, memo):
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            # 🚨 [수정] client 대신 model, tokenizer, device 처리
            if k in ["model", "tokenizer", "device"] and not isinstance(v, str):
                v = v.__class__.__name__ # 객체 대신 클래스 이름(문자열) 저장
            setattr(result, k, deepcopy(v, memo))
        return result

    # -------------------------------------------------
    # 🚨 [핵심 교체] chat (OpenAI API -> Hugging Face)
    # -------------------------------------------------
    def chat(self):
        # 1. Kanana가 이해할 수 있는 단일 문자열 프롬프트로 변환
        # (Kanana instruct 형식에 맞춰야 함. 예: "USER: ... \nASSISTANT:")
        prompt_string = self._format_conversation_for_kanana(self.conversation)
        
        inputs = self.tokenizer(prompt_string, return_tensors="pt").to(self.device)
        
        # 2. 시드 고정 (재현성)
        torch.manual_seed(self.seed)

        # 3. 모델 추론 (OpenAI 파라미터와 매칭)
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=self.max_tokens,
            temperature=self.temperature,
            do_sample=True, # (temperature를 적용하려면 True)
            eos_token_id=self.tokenizer.eos_token_id
        )
        
        # 4. 응답 디코딩 (입력 프롬프트 부분 제외)
        response_text = self.tokenizer.decode(
            outputs[0][inputs['input_ids'].shape[1]:], 
            skip_special_tokens=True
        )

        return response_text

    # -------------------------------------------------
    # [동일] update_conversation_tracking은 ChatGPTAgent와 100% 동일합니다.
    # -------------------------------------------------
    def update_conversation_tracking(self, role, message):
        self.conversation.append({"role": role, "content": message})

    # -------------------------------------------------
    # [신규] Kanana 프롬프트 형식을 위한 헬퍼 함수
    # -------------------------------------------------
    def _format_conversation_for_kanana(self, conversation: list) -> str:
        """
        OpenAI의 [system, user, assistant] 대화 목록을
        Kanana Instruct 형식의 단일 문자열로 변환합니다.
        (참고: Kanana의 정확한 프롬프트 템플릿을 확인해야 합니다.)
        """
        prompt_string = ""
        for msg in conversation:
            role = msg['role']
            content = msg['content']
            if role == 'system':
                # Kanana는 시스템 프롬프트를 맨 앞에 둘 수 있습니다.
                prompt_string += f"{content}\n\n" 
            elif role == 'user':
                prompt_string += f"USER: {content}\n"
            elif role == 'assistant':
                prompt_string += f"ASSISTANT: {content}\n"
        
        # 모델이 응답할 차례
        prompt_string += "ASSISTANT:"
        return prompt_string

# (agents/kanana_agent.py 파일 하단에 추가)

class SelfCheckingKananaAgent(KananaAgent, SelfCheckingAgent):
    """
    KananaAgent에 SelfCheckingAgent의 로직을 결합합니다.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)