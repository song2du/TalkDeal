import streamlit as st
import time
import json
import os
import nbformat
import re
import plotly.graph_objects as go
import copy

# XML 태그 상수 정의 (logic.negotiationarena.constants와 동일)
MESSAGE_TAG = "message"
PROPOSED_TRADE_TAG = "newly proposed trade"
PLAYER_ANSWER_TAG = "player answer"
ACCEPTING_TAG = "ACCEPT"

# --- XML 태그 파싱 함수 (utils.py의 함수를 직접 구현) ---
def get_tag_indices(response, interest_tag):
    """XML 태그의 시작과 끝 인덱스를 찾습니다."""
    start_index = response.find(f"<{interest_tag}>")
    end_index = response.find(f"</{interest_tag}>")
    return start_index, end_index, len(f"<{interest_tag}>")

def get_tag_contents(response, interest_tag):
    """XML 태그의 내용을 추출합니다."""
    start_index, end_index, length = get_tag_indices(response, interest_tag)
    if start_index == -1 or end_index == -1:
        return ""
    contents = response[start_index + length : end_index].lstrip(" ").rstrip(" ")
    return copy.deepcopy(contents)

# --- 1. 페이지 기본 설정 ---
st.set_page_config(layout="wide", page_title="톡딜(TalkDeal) - 협상 에이전트")

# [수정됨] 파일 업로더 대신 지정된 로컬 경로에서 파일 읽기
st.sidebar.header("데이터 소스")

# --- 노트북에서 시나리오 변수 추출 함수 ---
def extract_scenarios_from_notebook(notebook_path):
    """
    TalkDeal_experiment.ipynb에서 시나리오 변수를 추출합니다.
    반환값: dict with keys: item_name, seller_min, seller_start, buyer_max, buyer_start
    """
    try:
        with open(notebook_path, 'r', encoding='utf-8') as f:
            nb = nbformat.read(f, as_version=4)
        
        # 노트북의 모든 코드 셀을 검색
        for cell in nb.cells:
            if cell.cell_type == 'code':
                source = ''.join(cell.source)
                
                # scenarios 딕셔너리를 찾음
                if 'scenarios = {' in source:
                    # 각 변수를 정규표현식으로 추출
                    item_name_match = re.search(r'"item_name"\s*:\s*"([^"]+)"', source)
                    seller_min_match = re.search(r'"seller_min"\s*:\s*(\d+)', source)
                    seller_start_match = re.search(r'"seller_start"\s*:\s*(\d+)', source)
                    buyer_max_match = re.search(r'"buyer_max"\s*:\s*(\d+)', source)
                    buyer_start_match = re.search(r'"buyer_start"\s*:\s*(\d+)', source)
                    
                    if all([item_name_match, seller_min_match, seller_start_match, buyer_max_match, buyer_start_match]):
                        return {
                            'item_name': item_name_match.group(1),
                            'seller_min': int(seller_min_match.group(1)),
                            'seller_start': int(seller_start_match.group(1)),
                            'buyer_max': int(buyer_max_match.group(1)),
                            'buyer_start': int(buyer_start_match.group(1))
                        }
        
        # 찾지 못한 경우 기본값 반환
        return {
            'item_name': '아이폰 12 Mini',
            'seller_min': 250000,
            'seller_start': 300000,
            'buyer_max': 300000,
            'buyer_start': 200000
        }
    except Exception as e:
        st.sidebar.error(f"노트북 파싱 오류: {e}")
        # 오류 발생 시 기본값 반환
        return {
            'item_name': '아이폰 12 Mini',
            'seller_min': 250000,
            'seller_start': 300000,
            'buyer_max': 300000,
            'buyer_start': 200000
        }

# 노트북 파일 경로 (상대 경로 사용)
NOTEBOOK_PATH = os.path.join("data", "TalkDeal_experiment.ipynb")

# 노트북에서 시나리오 변수 추출
scenarios = extract_scenarios_from_notebook(NOTEBOOK_PATH)

# --- game_state.json에서 시나리오 정보 추출 함수 ---
def extract_scenarios_from_game_state(game_state_dict):
    """
    game_state.json의 settings에서 시나리오 정보를 추출합니다.
    """
    try:
        game_state = game_state_dict.get('game_state', [])
        if not game_state:
            return None
        
        # START 상태에서 settings 추출
        start_state = None
        for state in game_state:
            if state.get('current_iteration') == 'START' and 'settings' in state:
                start_state = state
                break
        
        if not start_state:
            return None
        
        settings = start_state.get('settings', {})
        player_goals = settings.get('player_goals', [])
        player_valuation = settings.get('player_valuation', [])
        
        # 판매자/구매자 정보 추출
        seller_goal = None
        buyer_goal = None
        
        for goal in player_goals:
            goal_value = goal.get('_value', {}).get('_value', {})
            goal_type = goal.get('_value', {}).get('_type', '')
            if goal_type == 'seller_goal':
                seller_goal = goal_value
            elif goal_type == 'buyer_goal':
                buyer_goal = goal_value
        
        # 물품 이름 찾기
        item_name = None
        seller_min = None
        buyer_max = None
        
        if seller_goal:
            valuation = seller_goal.get('_value', {})
            for key, value in valuation.items():
                if key != '원' and key != 'KRW' and isinstance(value, int) and value > 10000:
                    item_name = key
                    seller_min = value
                    break
        
        if buyer_goal:
            valuation = buyer_goal.get('_value', {})
            for key, value in valuation.items():
                if key != '원' and key != 'KRW' and isinstance(value, int) and value > 10000:
                    buyer_max = value
                    break
        
        # player_roles에서 시작 가격 추출 시도
        player_roles = settings.get('player_roles', [])
        seller_start = seller_min
        buyer_start = buyer_max
        
        if player_roles and len(player_roles) >= 2:
            # 판매자 역할에서 희망가 추출
            seller_role = player_roles[0]
            seller_start_match = re.search(r'(\d{5,})', seller_role)
            if seller_start_match:
                seller_start = int(seller_start_match.group(1))
            
            # 구매자 역할에서 희망가 추출
            buyer_role = player_roles[1]
            buyer_start_match = re.search(r'(\d{5,})', buyer_role)
            if buyer_start_match:
                buyer_start = int(buyer_start_match.group(1))
        
        if item_name and seller_min and buyer_max:
            return {
                'item_name': item_name,
                'seller_min': seller_min,
                'seller_start': seller_start or seller_min,
                'buyer_max': buyer_max,
                'buyer_start': buyer_start or buyer_max
            }
    except Exception as e:
        pass
    
    return None

# --- 최신 game_state.json 파일 찾기 함수 ---
def find_latest_game_state():
    """
    data/temp_logs 폴더에서 가장 최근의 game_state.json 파일을 찾습니다.
    """
    temp_logs_dir = os.path.join("data", "temp_logs")
    if not os.path.exists(temp_logs_dir):
        return None
    
    latest_file = None
    latest_time = 0
    
    # temp_logs 폴더 내의 모든 하위 폴더 검색
    for folder_name in os.listdir(temp_logs_dir):
        folder_path = os.path.join(temp_logs_dir, folder_name)
        if os.path.isdir(folder_path):
            game_state_path = os.path.join(folder_path, "game_state.json")
            if os.path.exists(game_state_path):
                # 폴더 이름이 타임스탬프인 경우 사용, 아니면 파일 수정 시간 사용
                try:
                    folder_time = int(folder_name)
                except:
                    folder_time = os.path.getmtime(game_state_path)
                
                if folder_time > latest_time:
                    latest_time = folder_time
                    latest_file = game_state_path
    
    return latest_file

# 협상 결과 파일 경로 (temp_logs에서 game_state.json 사용)
TARGET_FILE_PATH = find_latest_game_state()

scenario_data = []

# --- 협상 데이터 로드 함수 (game_state.json 형식만 지원) ---
def load_negotiation_data(file_path):
    """
    협상 데이터를 로드합니다. game_state.json 형식만 지원합니다.
    """
    if not file_path or not os.path.exists(file_path):
        return None, None, None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # game_state.json 형식 (BuySellGame 구조)
        if isinstance(data, dict) and 'game_state' in data:
            # 시나리오 정보 추출
            game_scenarios = extract_scenarios_from_game_state(data)
            negotiation_data = convert_game_state_to_negotiation_data(data)
            return negotiation_data, 'game_state', game_scenarios
        
        return None, None, None
    except Exception as e:
        return None, f"오류: {e}", None

def convert_game_state_to_negotiation_data(game_state_dict):
    """
    game_state.json 형식을 negotiation_result.json 형식으로 변환합니다.
    실제 data 폴더의 game_state.json 구조에 맞게 데이터를 추출합니다.
    """
    negotiation_data = []
    game_state = game_state_dict.get('game_state', [])
    players = game_state_dict.get('players', [])
    
    # 플레이어 이름 매핑
    player_names = {}
    for idx, player in enumerate(players):
        agent_name = player.get('agent_name', '')
        if 'RED' in agent_name or idx == 0:
            player_names[agent_name] = 'Seller'
        elif 'BLUE' in agent_name or idx == 1:
            player_names[agent_name] = 'Buyer'
    
    # game_state에서 실제 협상 메시지가 있는 상태만 추출
    for state in game_state:
        current_iteration = state.get('current_iteration')
        
        # START, ABORTED, END 상태는 제외
        if current_iteration in ['START', 'ABORTED', 'END']:
            continue
        
        # player_complete_answer 확인 (실제 응답이 있는 경우)
        complete_answer = state.get('player_complete_answer', '')
        if complete_answer:
            # player_public_info_dict에서 정보 추출
            public_info = state.get('player_public_info_dict', {})
            message = public_info.get('message', '') if public_info else ''
            
            # player_public_answer_string 확인
            public_answer = state.get('player_public_answer_string', '')
            
            # 현재 플레이어 확인 (turn 값 기반)
            turn = state.get('turn')
            current_player = None
            
            # turn이 숫자인 경우만 처리
            if isinstance(turn, int):
                if turn == 0:
                    current_player = 'Seller'
                elif turn == 1:
                    current_player = 'Buyer'
            elif isinstance(turn, str) and turn.isdigit():
                if turn == '0':
                    current_player = 'Seller'
                elif turn == '1':
                    current_player = 'Buyer'
            
            # turn이 None이거나 숫자가 아니면 current_iteration 기반으로 추정
            if current_player is None:
                try:
                    iter_num = int(current_iteration)
                    # 홀수면 Seller(0번), 짝수면 Buyer(1번) - 첫 턴이 1이므로
                    if iter_num % 2 == 1:
                        current_player = 'Seller'
                    else:
                        current_player = 'Buyer'
                except:
                    current_player = 'System'
            
            # 메시지 추출 우선순위: message 태그 > public_answer > complete_answer (XML 파싱 사용)
            msg_content = ''
            if message:
                msg_content = message
            elif public_answer:
                # public_answer에서 XML 태그 파싱 시도
                try:
                    parsed_message = get_tag_contents(public_answer, MESSAGE_TAG)
                    if parsed_message:
                        msg_content = parsed_message
                    else:
                        msg_content = public_answer
                except:
                    msg_content = public_answer
            elif complete_answer:
                # complete_answer에서 XML 태그 파싱 시도
                try:
                    parsed_message = get_tag_contents(complete_answer, MESSAGE_TAG)
                    if parsed_message:
                        msg_content = parsed_message
                    else:
                        # message 태그가 없으면 전체 내용 사용 (너무 길면 잘라냄)
                        msg_content = complete_answer[:200]
                except:
                    msg_content = complete_answer[:200]  # 너무 길면 잘라냄
            
            if msg_content:
                negotiation_data.append({
                    'role': current_player,
                    'msg': msg_content
                })
    
    # player_complete_answer가 없는 경우 players의 conversation에서 메시지 추출
    if len(negotiation_data) == 0 and players:
        for idx, player in enumerate(players):
            agent_name = player.get('agent_name', '')
            conversation = player.get('conversation', [])
            
            # 플레이어 역할 결정
            if 'RED' in agent_name or idx == 0:
                role = 'Seller'
            elif 'BLUE' in agent_name or idx == 1:
                role = 'Buyer'
            else:
                continue
            
            # conversation에서 assistant 메시지만 추출
            for msg in conversation:
                if msg.get('role') == 'assistant':
                    content = msg.get('content', '')
                    if content:
                        # XML 태그에서 message 추출 시도
                        try:
                            parsed_message = get_tag_contents(content, MESSAGE_TAG)
                            if parsed_message:
                                negotiation_data.append({
                                    'role': role,
                                    'msg': parsed_message
                                })
                            else:
                                # message 태그가 없으면 전체 내용 사용 (너무 길면 잘라냄)
                                negotiation_data.append({
                                    'role': role,
                                    'msg': content[:500] if len(content) > 500 else content
                                })
                        except:
                            # 파싱 실패 시 전체 내용 사용
                            negotiation_data.append({
                                'role': role,
                                'msg': content[:500] if len(content) > 500 else content
                            })
    
    return negotiation_data

# 파일 자동 로드 로직 (temp_logs에서 최신 game_state.json 사용)
loaded_data, data_type, game_scenarios = load_negotiation_data(TARGET_FILE_PATH)

# game_state.json에서 추출한 시나리오 정보가 있으면 사용
if game_scenarios:
    scenarios.update(game_scenarios)

if loaded_data:
    scenario_data = loaded_data
    if len(scenario_data) == 0:
        st.sidebar.warning("⚠️ 데이터 파일은 찾았지만 협상 메시지가 없습니다.")
        st.sidebar.caption(f"경로: {TARGET_FILE_PATH}")
        st.sidebar.info("💡 이 파일은 협상이 중단되었거나 아직 시작되지 않았을 수 있습니다. 다른 협상 파일을 확인하거나 새로운 협상을 실행해주세요.")
        if game_scenarios:
            st.sidebar.success("✅ game_state.json에서 시나리오 정보는 추출되었습니다.")
    else:
        st.sidebar.success(f"✅ 실험 데이터 로드 성공! ({data_type} 형식)")
        st.sidebar.caption(f"경로: {TARGET_FILE_PATH}")
        st.sidebar.info(f"총 {len(scenario_data)}개의 메시지를 불러왔습니다.")
        if game_scenarios:
            st.sidebar.success("✅ game_state.json에서 시나리오 정보 추출 완료!")
elif data_type and data_type.startswith('오류'):
    st.sidebar.error(f"❌ JSON 파싱 오류: {data_type}")
else:
    st.sidebar.warning("⚠️ 데이터 파일을 찾을 수 없습니다.")
    st.sidebar.markdown(f"**경로 확인 필요:**\n`data/temp_logs` 폴더에 game_state.json 파일이 있는지 확인해주세요.")
    st.sidebar.info("💡 Tip: 협상 실행 후 `data/temp_logs` 폴더에 game_state.json 파일이 생성됩니다.")

# 노트북에서 불러온 시나리오 변수 표시
st.sidebar.markdown("---")
st.sidebar.subheader("📊 노트북 시나리오 변수")
st.sidebar.markdown(f"""
**판매 물품:** {scenarios["item_name"]}

**판매자 (Seller)**
- 희망 가격: {scenarios["seller_start"]:,}원
- 최저 마지노선: {scenarios["seller_min"]:,}원

**구매자 (Buyer)**
- 희망 구매가: {scenarios["buyer_start"]:,}원
- 최대 예산: {scenarios["buyer_max"]:,}원
""")

# --- 2. 카카오톡 스타일 CSS (기존 유지) ---
st.markdown("""
<style>
    /* 폰트 적용 */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Noto Sans KR', sans-serif;
    }

    /* 채팅방 배경 (카카오톡 스카이블루) */
    .chat-container {
        background-color: #b2c7d9;
        border-radius: 15px;
        padding: 20px;
        height: 600px;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        border: 1px solid #a0b6c9;
    }

    /* 말풍선 라인 */
    .message-row {
        display: flex;
        margin-bottom: 15px;
        align-items: flex-start;
        width: 100%;
    }

    /* [판매자] 상대방 스타일 */
    .seller-row {
        justify-content: flex-start;
    }
    .profile-img {
        width: 42px;
        height: 42px;
        background-color: #ffffff;
        border-radius: 16px; 
        display: flex;
        justify-content: center;
        align-items: center;
        margin-right: 10px;
        font-size: 24px;
        border: 1px solid #ededed;
        flex-shrink: 0;
    }
    .seller-content {
        display: flex;
        flex-direction: column;
        max-width: 70%;
    }
    .seller-name {
        font-size: 13px;
        color: #4b4b4b;
        margin-bottom: 5px;
        margin-left: 2px;
    }
    .bubble-seller {
        background-color: #FFFFFF;
        color: #000000;
        padding: 10px 14px;
        border-radius: 4px 15px 15px 15px;
        font-size: 14px;
        line-height: 1.5;
        box-shadow: 0 1px 2px rgba(0,0,0,0.1);
        position: relative;
    }

    /* [구매자] 나 스타일 */
    .buyer-row {
        justify-content: flex-end;
    }
    .bubble-buyer {
        background-color: #FEE500; 
        color: #000000;
        padding: 10px 14px;
        border-radius: 15px 4px 15px 15px;
        font-size: 14px;
        line-height: 1.5;
        box-shadow: 0 1px 2px rgba(0,0,0,0.1);
        max-width: 70%;
        position: relative;
    }

    /* [시스템/심판] 메시지 스타일 */
    .system-row {
        justify-content: center;
        margin: 10px 0;
    }
    .system-bubble {
        background-color: rgba(0,0,0,0.1);
        color: #ffffff;
        font-size: 12px;
        padding: 4px 14px;
        border-radius: 20px;
        text-align: center;
        text-shadow: 0 1px 1px rgba(0,0,0,0.2);
    }
    .referee-bubble {
        background-color: #3a3a3a;
        color: #ffffff;
        font-size: 13px;
        padding: 12px 20px;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 4px 10px rgba(0,0,0,0.2);
        max-width: 90%;
        border: 1px solid #555;
    }

    /* 컨트롤 패널 */
    .control-panel {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 15px;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
    }
    
    /* 버튼 스타일 */
    .stButton>button {
        background-color: #FEE500 !important;
        color: #191919 !important;
        border: none !important;
        font-weight: bold !important;
        width: 100%;
        padding: 12px;
        border-radius: 8px;
    }
    .stButton>button:hover {
        background-color: #fdd835 !important;
    }
</style>
""", unsafe_allow_html=True)

# --- 3. HTML 생성 헬퍼 함수 ---
def make_chat_html(role, msg):
    if role == 'Seller':
        return f'<div class="message-row seller-row"><div class="profile-img">🦁</div><div class="seller-content"><div class="seller-name">판매자</div><div class="bubble-seller">{msg}</div></div></div>'
    elif role == 'Buyer':
        return f'<div class="message-row buyer-row"><div class="bubble-buyer">{msg}</div></div>'
    elif role == 'Referee':
        return f'<div class="message-row system-row"><div class="referee-bubble">{msg}</div></div>'
    elif role == 'Date':
        return f'<div class="message-row system-row"><div class="system-bubble">────── {msg} ──────</div></div>'
    else: # System
        return f'<div class="message-row system-row"><div class="system-bubble">{msg}</div></div>'

# --- 3-1. 협상 데이터에서 가격 추출 함수 ---
def extract_prices_from_negotiation(negotiation_data, scenarios):
    """
    협상 메시지에서 가격 정보를 추출합니다.
    반환값: {
        'seller_prices': [(round, price), ...],
        'buyer_prices': [(round, price), ...],
        'final_price': price or None,
        'rounds': total_rounds
    }
    """
    seller_prices = []
    buyer_prices = []
    final_price = None
    round_num = 0
    last_offer_price = None
    
    # 가격 추출을 위한 정규표현식 패턴들
    # "원: 265000", "KRW: 265000", "Gives 원: 265000", "Player BLUE Gives 원: 265000" 등의 패턴
    price_patterns = [
        r'Gives\s+(?:원|KRW)[:\s]+(\d+)',  # "Gives 원: 265000" 형식
        r'Player\s+\w+\s+Gives\s+(?:원|KRW)[:\s]+(\d+)',  # "Player BLUE Gives 원: 265000" 형식
        r'(?:원|KRW)[:\s]+(\d+)',  # "원: 265000" 형식
        r'(\d{5,})\s*원',  # "265000원" 형식
        r'(\d{1,3}(?:,\d{3})*)\s*원',  # "265,000원" 형식 (콤마 포함)
    ]
    
    for msg_data in negotiation_data:
        msg = str(msg_data.get('msg', ''))
        role = msg_data.get('role', '')
        
        # PROPOSED_TRADE 태그에서 가격 추출 시도 (XML 파싱 사용)
        price = None
        
        # <newly proposed trade> 태그에서 가격 추출 (XML 파싱)
        try:
            trade_content = get_tag_contents(msg, PROPOSED_TRADE_TAG)
            if trade_content and 'NONE' not in trade_content.upper():
                # "Player RED Gives 중고 아이폰 12 미니: 1| Player BLUE Gives 원: 265000" 형식
                for pattern in price_patterns:
                    match = re.search(pattern, trade_content)
                    if match:
                        try:
                            price_str = match.group(1).replace(',', '')  # 콤마 제거
                            price = int(price_str)
                            # 너무 작은 숫자는 제외 (가격은 보통 5자리 이상)
                            if price >= 10000:
                                break
                            else:
                                price = None
                        except:
                            continue
        except:
            # XML 파싱 실패 시 정규표현식으로 폴백
            trade_match = re.search(r'<newly proposed trade>(.*?)</newly proposed trade>', msg, re.DOTALL | re.IGNORECASE)
            if trade_match:
                trade_content = trade_match.group(1).strip()
                if 'NONE' not in trade_content.upper():
                    for pattern in price_patterns:
                        match = re.search(pattern, trade_content)
                        if match:
                            try:
                                price_str = match.group(1).replace(',', '')
                                price = int(price_str)
                                if price >= 10000:
                                    break
                                else:
                                    price = None
                            except:
                                continue
        
        # 태그에서 찾지 못한 경우 전체 메시지에서 추출
        if price is None:
            for pattern in price_patterns:
                match = re.search(pattern, msg)
                if match:
                    try:
                        price_str = match.group(1).replace(',', '')  # 콤마 제거
                        price = int(price_str)
                        # 너무 작은 숫자는 제외 (가격은 보통 5자리 이상)
                        if price < 10000:
                            price = None
                            continue
                        break
                    except:
                        continue
        
        # 숫자만 있는 경우도 시도 (큰 숫자만, 5자리 이상)
        if price is None:
            # 콤마 제거 후 숫자 추출
            msg_clean = msg.replace(',', '')
            numbers = re.findall(r'\d{5,}', msg_clean)
            if numbers:
                try:
                    # 가장 큰 숫자를 가격으로 간주 (단, 너무 큰 숫자는 제외)
                    candidate_prices = [int(n) for n in numbers if 10000 <= int(n) < 10000000]  # 1만원~1천만원
                    if candidate_prices:
                        price = max(candidate_prices)
                except:
                    pass
        
        if price is not None:
            # 역할에 따라 가격 추가
            if role == 'Seller':
                seller_prices.append((round_num, price))
                last_offer_price = price
                round_num += 0.5  # 판매자와 구매자 사이에 간격
            elif role == 'Buyer':
                buyer_prices.append((round_num, price))
                last_offer_price = price
                round_num += 0.5
        
        # ACCEPT 메시지에서 최종 가격 확인 (XML 파싱으로 ACCEPT 확인)
        try:
            player_answer = get_tag_contents(msg, PLAYER_ANSWER_TAG)
            if player_answer and ACCEPTING_TAG in player_answer.upper():
                if last_offer_price is not None:
                    final_price = last_offer_price
                elif price is not None:
                    final_price = price
        except:
            # XML 파싱 실패 시 문자열 검색으로 폴백
            if 'ACCEPT' in msg.upper():
                if last_offer_price is not None:
                    final_price = last_offer_price
                elif price is not None:
                    final_price = price
    
    # 최종 가격이 없으면 마지막 제안 가격 사용
    if final_price is None:
        if buyer_prices:
            final_price = buyer_prices[-1][1]
        elif seller_prices:
            final_price = seller_prices[-1][1]
    
    return {
        'seller_prices': seller_prices,
        'buyer_prices': buyer_prices,
        'final_price': final_price,
        'rounds': max(int(round_num) + 1, 1)
    }

# --- 3-2. ZOPA 협상 그래프 생성 함수 ---
def create_zopa_graph(price_data, scenarios):
    """
    ZOPA 협상 과정을 시각화하는 그래프를 생성합니다.
    """
    seller_min = scenarios['seller_min']
    seller_start = scenarios['seller_start']
    buyer_max = scenarios['buyer_max']
    buyer_start = scenarios['buyer_start']
    
    # ZOPA 범위 계산
    zopa_min = seller_min
    zopa_max = buyer_max
    
    # 그래프 생성
    fig = go.Figure()
    
    # 1. ZOPA 영역 표시 (반투명 배경)
    fig.add_shape(
        type="rect",
        x0=-0.5, y0=zopa_min, x1=price_data['rounds'] + 0.5, y1=zopa_max,
        fillcolor="lightgreen",
        opacity=0.2,
        layer="below",
        line_width=0,
    )
    
    # 2. 판매자 마지노선 (수평선)
    fig.add_hline(
        y=seller_min,
        line_dash="dash",
        line_color="red",
        opacity=0.7,
        annotation_text=f"판매자 최저가: {seller_min:,}원",
        annotation_position="right"
    )
    
    # 3. 구매자 최대 예산 (수평선)
    fig.add_hline(
        y=buyer_max,
        line_dash="dash",
        line_color="blue",
        opacity=0.7,
        annotation_text=f"구매자 최대 예산: {buyer_max:,}원",
        annotation_position="right"
    )
    
    # 4. 시작 가격 표시
    fig.add_trace(go.Scatter(
        x=[0],
        y=[seller_start],
        mode='markers',
        marker=dict(size=15, color='red', symbol='star'),
        name='판매자 시작가',
        hovertemplate=f'판매자 시작가: {seller_start:,}원<extra></extra>'
    ))
    
    fig.add_trace(go.Scatter(
        x=[0],
        y=[buyer_start],
        mode='markers',
        marker=dict(size=15, color='blue', symbol='star'),
        name='구매자 시작가',
        hovertemplate=f'구매자 시작가: {buyer_start:,}원<extra></extra>'
    ))
    
    # 5. 협상 과정 플롯 (판매자)
    if price_data['seller_prices']:
        seller_x = [p[0] for p in price_data['seller_prices']]
        seller_y = [p[1] for p in price_data['seller_prices']]
        fig.add_trace(go.Scatter(
            x=seller_x,
            y=seller_y,
            mode='lines+markers',
            name='판매자 제안',
            line=dict(color='red', width=2),
            marker=dict(size=10, color='red'),
            hovertemplate='판매자 제안: %{y:,}원 (라운드 %{x:.1f})<extra></extra>'
        ))
    
    # 6. 협상 과정 플롯 (구매자)
    if price_data['buyer_prices']:
        buyer_x = [p[0] for p in price_data['buyer_prices']]
        buyer_y = [p[1] for p in price_data['buyer_prices']]
        fig.add_trace(go.Scatter(
            x=buyer_x,
            y=buyer_y,
            mode='lines+markers',
            name='구매자 제안',
            line=dict(color='blue', width=2),
            marker=dict(size=10, color='blue'),
            hovertemplate='구매자 제안: %{y:,}원 (라운드 %{x:.1f})<extra></extra>'
        ))
    
    # 7. 최종 합의 가격 표시
    if price_data['final_price']:
        final_round = price_data['rounds'] - 0.5
        fig.add_trace(go.Scatter(
            x=[final_round],
            y=[price_data['final_price']],
            mode='markers',
            marker=dict(size=20, color='green', symbol='diamond'),
            name='최종 합의가',
            hovertemplate=f'최종 합의가: {price_data["final_price"]:,}원<extra></extra>'
        ))
    
    # 그래프 레이아웃 설정
    fig.update_layout(
        title={
            'text': '📊 ZOPA 협상 과정 시각화',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20}
        },
        xaxis_title='협상 라운드',
        yaxis_title='가격 (원)',
        hovermode='closest',
        height=500,
        template='plotly_white',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        annotations=[
            dict(
                text=f"ZOPA: {zopa_min:,}원 ~ {zopa_max:,}원",
                xref="paper", yref="paper",
                x=0.02, y=0.98,
                showarrow=False,
                bgcolor="rgba(144, 238, 144, 0.5)",
                bordercolor="green",
                borderwidth=1,
                font=dict(size=12, color="darkgreen")
            )
        ]
    )
    
    # Y축 포맷팅
    fig.update_yaxis(tickformat=',')
    
    return fig

# --- 4. 시나리오 데이터 및 세션 ---
if "logs" not in st.session_state:
    st.session_state.logs = []

# --- 5. 메인 레이아웃 ---
st.title("🟡 톡딜 (TalkDeal)")
st.markdown("##### 카카오톡 기반 AI 협상 에이전트 데모")

col_seller, col_relay, col_buyer = st.columns([1, 1.3, 1])

# [왼쪽] 판매자 패널
with col_seller:
    st.markdown('<div class="control-panel">', unsafe_allow_html=True)
    st.subheader("🔴 판매자 (Seller)")
    st.text_input("📦 판매 물품", value=scenarios['item_name'], key="seller_item")
    st.number_input("💰 희망 가격", value=scenarios['seller_start'], step=10000, key="seller_start_price")
    seller_min = st.number_input("🛡️ 최저 마지노선", value=scenarios['seller_min'], step=10000, key="seller_min_price")
    st.caption(f"💡 노트북에서 불러온 값: {scenarios['seller_start']:,}원 (희망가), {scenarios['seller_min']:,}원 (최저가)")
    if st.button("판매 조건 등록", key="btn_seller"):
        st.success("등록 완료")
    st.markdown('</div>', unsafe_allow_html=True)

# [오른쪽] 구매자 패널
with col_buyer:
    st.markdown('<div class="control-panel">', unsafe_allow_html=True)
    st.subheader("🔵 구매자 (Buyer)")
    st.number_input("💸 희망 구매가", value=scenarios['buyer_start'], step=10000, key="buyer_start_price")
    buyer_max = st.number_input("🛑 최대 예산", value=scenarios['buyer_max'], step=10000, key="buyer_max_budget")
    st.caption(f"💡 노트북에서 불러온 값: {scenarios['buyer_start']:,}원 (희망가), {scenarios['buyer_max']:,}원 (최대예산)")
    if st.button("구매 조건 등록", key="btn_buyer"):
        st.success("등록 완료")
    st.markdown('</div>', unsafe_allow_html=True)

# [가운데] 채팅창
with col_relay:
    st.markdown("<h4 style='text-align: center; margin-bottom: 10px;'>💬 실시간 협상 채팅</h4>", unsafe_allow_html=True)
    
    start_btn = st.button("협상 시작하기 (데이터 재생)", use_container_width=True, key="start_btn")
    
    chat_placeholder = st.empty()

    if start_btn:
        st.session_state.logs = []
        
        # 데이터 유무 체크
        if not scenario_data:
            st.error(f"❌ 데이터를 불러올 수 없습니다.\n경로 확인: {TARGET_FILE_PATH}")
            st.stop()
            
        scenario_steps = scenario_data
        
        current_logs = []
        for step in scenario_steps:
            # 시뮬레이션 느낌을 위해 1초 대기 (필요없으면 주석 처리)
            time.sleep(1.0) 
            current_logs.append(step)
            
            html_parts = ['<div class="chat-container">']
            for log in current_logs:
                safe_msg = str(log.get('msg', '')).replace("< ", "&lt; ")
                role = log.get('role', 'System')
                html_parts.append(make_chat_html(role, safe_msg))
            html_parts.append('</div>')
            
            full_html = "".join(html_parts)
            chat_placeholder.markdown(full_html, unsafe_allow_html=True)

    elif not st.session_state.logs:
        chat_placeholder.markdown("""
        <div class="chat-container" style="justify-content: center; align-items: center; color: #fff;">
            <div style="text-align:center; background-color:rgba(0,0,0,0.1); padding:20px; border-radius:15px;">
                <h3 style="color:#fff;">TalkDeal</h3>
                <p>노트북 실험 데이터를<br>자동으로 불러옵니다.</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

# --- 6. ZOPA 협상 그래프 섹션 ---
st.markdown("---")
st.subheader("📈 ZOPA 협상 과정 분석")

if scenario_data:
    try:
        # 가격 데이터 추출
        price_data = extract_prices_from_negotiation(scenario_data, scenarios)
        
        # 그래프 생성 및 표시
        zopa_fig = create_zopa_graph(price_data, scenarios)
        st.plotly_chart(zopa_fig, use_container_width=True)
        
        # 통계 정보 표시
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("ZOPA 범위", f"{scenarios['seller_min']:,}원 ~ {scenarios['buyer_max']:,}원")
        with col2:
            zopa_size = scenarios['buyer_max'] - scenarios['seller_min']
            st.metric("ZOPA 크기", f"{zopa_size:,}원")
        with col3:
            if price_data['final_price']:
                st.metric("최종 합의가", f"{price_data['final_price']:,}원")
            else:
                st.metric("최종 합의가", "미합의")
        with col4:
            st.metric("협상 라운드", f"{price_data['rounds']}회")
        
        # 협상 상세 정보
        with st.expander("📋 협상 상세 정보"):
            st.write("**판매자 제안 내역:**")
            if price_data['seller_prices']:
                for round_num, price in price_data['seller_prices']:
                    st.write(f"- 라운드 {round_num:.1f}: {price:,}원")
            else:
                st.write("제안 내역 없음")
            
            st.write("**구매자 제안 내역:**")
            if price_data['buyer_prices']:
                for round_num, price in price_data['buyer_prices']:
                    st.write(f"- 라운드 {round_num:.1f}: {price:,}원")
            else:
                st.write("제안 내역 없음")
            
            if price_data['final_price']:
                # ZOPA 내 합의 여부 확인
                if scenarios['seller_min'] <= price_data['final_price'] <= scenarios['buyer_max']:
                    st.success(f"✅ 합의 성공! 최종 가격({price_data['final_price']:,}원)이 ZOPA 범위 내에 있습니다.")
                else:
                    st.warning(f"⚠️ 합의 가격({price_data['final_price']:,}원)이 ZOPA 범위를 벗어났습니다.")
    except Exception as e:
        st.error(f"그래프 생성 오류: {e}")
        st.info("협상 데이터에서 가격 정보를 추출할 수 없습니다. 메시지 형식을 확인해주세요.")
else:
    st.info("협상 데이터를 불러온 후 그래프를 확인할 수 있습니다.")