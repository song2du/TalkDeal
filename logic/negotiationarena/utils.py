import os
import copy
from logic.negotiationarena.agents import ChatGPTAgent, ClaudeAgent


def extract_multiple_tags(response, interest_tags):
    """
    Extracts multiple tags from a response
    :param response:
    :param interest_tags:
    :return:
    """
    return [get_tag_contents(response, tag) for tag in interest_tags]


def factory_agent(name, agent_name):
    """
    Simple factory to create agents
    :param name:
    :param agent_name:
    :return:
    """
    if name == "gpt-4":
        return ChatGPTAgent(agent_name=agent_name, model="gpt-4-1106-preview")
    elif name == "claude-2":
        return ClaudeAgent(agent_name=agent_name, model="claude-2")
    elif name == "claude-2.1":
        return ClaudeAgent(agent_name=agent_name, model="claude-2.1")
    elif name == "gpt-3.5":
        return ChatGPTAgent(agent_name=agent_name, model="gpt-3.5-turbo-1106")


def get_tag_contents(response, interest_tag):
    start_index, end_index, length = get_tag_indices(response, interest_tag)
    contents = (
        response[start_index + length : end_index].lstrip(" ").rstrip(" ")
    )
    return copy.deepcopy(contents)


def get_tag_indices(response, interest_tag):
    start_index = response.find(f"<{interest_tag}>")
    end_index = response.find(f"</{interest_tag}>")
    return start_index, end_index, len(f"<{interest_tag}>")


def from_name_and_tag_to_message(name, tag):
    return f"<{tag}> {name} </{tag}>"


def text_to_dict(s):
    result = {}
    if not s:
        return result

    # 1. 콤마(,)를 기준으로 먼저 나눕니다.
    items = s.split(",")
    
    for item in items:
        item = item.strip() # 앞뒤 공백 제거
        if not item: 
            continue # 빈 항목(예: 끝에 남은 콤마)이면 패스
            
        # 2. 콜론(:)을 기준으로 키와 값을 나눕니다.
        if ":" in item:
            parts = item.split(":")
            
            # 파트가 2개 이상일 경우 (Key: Value)
            if len(parts) >= 2:
                key = parts[0].strip()
                # 값 부분에 또 콜론이 있을 수 있으니 나머지를 합칩니다 (안전장치)
                val_str = "".join(parts[1:]).strip()
                
                try:
                    # 값이 숫자인 경우 정수로 변환
                    val = int(float(val_str)) # float 처리 후 int (안전장치)
                    result[key] = val
                except ValueError:
                    # 숫자가 아니면 그냥 문자열로 저장하거나 무시
                    continue
                    
    return result


def get_next_filename(prefix, folder="."):
    prefix = prefix + "_"
    if not os.path.exists(folder):
        return prefix[:-1]
    # List all files with the given prefix in the current directory
    files = [file for file in os.listdir(folder) if file.startswith(prefix)]

    # Extract the numeric part of the file names and find the maximum
    numbers = [
        int(file[len(prefix) :])
        for file in files
        if file[len(prefix) :].isdigit()
    ]

    # Determine the next integer in the sequence
    next_number = max(numbers, default=0) + 1

    # Generate the next file name
    next_filename = f"{prefix}{next_number}"

    return next_filename
