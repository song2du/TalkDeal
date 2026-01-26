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

# --- 기본 시나리오 값 설정 ---
scenarios = {
    'item_name': '아이폰 12 Mini',
    'seller_min': 250000,
    'seller_start': 320000,
    'buyer_max': 300000,
    'buyer_start': 230000
}

# --- 2. 카카오톡 스타일 CSS (기존 유지) ---

# --- 2. 카카오톡 스타일 CSS (기존 유지) ---
st.markdown("""
<style>
    /* 폰트 적용 */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Noto Sans KR', sans-serif;
    }
    
    /* 전체 페이지 배경 (카카오톡 스타일 - 따뜻한 톤 + 패턴) */
    .stApp {
        background: 
            radial-gradient(circle at 20% 50%, rgba(255, 255, 255, 0.3) 0%, transparent 50%),
            radial-gradient(circle at 80% 80%, rgba(255, 255, 255, 0.2) 0%, transparent 50%),
            repeating-linear-gradient(45deg, transparent, transparent 10px, rgba(255, 255, 255, 0.03) 10px, rgba(255, 255, 255, 0.03) 20px),
            linear-gradient(to bottom, #fef9f3 0%, #fdf5e6 50%, #f5e6d3 100%);
        background-attachment: fixed;
    }
    
    /* 메인 컨테이너 스타일 */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* 타이틀 스타일 */
    h1 {
        color: #2c3e50;
        text-shadow: 0 1px 3px rgba(0,0,0,0.1);
        font-weight: 700;
    }
    
    h5 {
        color: #6c757d;
        font-weight: 400;
    }
    
    h2, h3 {
        color: #495057;
    }
    
    /* 폼 컨테이너 스타일 (카드 스타일) */
    .stForm {
        background: white;
        border-radius: 20px;
        padding: 30px;
        box-shadow: 0 8px 30px rgba(0,0,0,0.12);
        border: 1px solid #e9ecef;
    }
    
    /* 입력 필드 스타일 */
    .stTextInput input, .stNumberInput input {
        border-radius: 10px;
        border: 2px solid #e9ecef;
        font-size: 14px;
        transition: all 0.3s ease;
    }
    
    .stTextInput input:focus, .stNumberInput input:focus {
        border-color: #FEE500;
        box-shadow: 0 0 0 3px rgba(254, 229, 0, 0.1);
    }
    
    /* 버튼 스타일 (카카오톡 옐로우) */
    .stButton>button {
        background: linear-gradient(135deg, #FEE500 0%, #FAD000 100%);
        color: #3c1e1e;
        font-weight: 700;
        border: none;
        border-radius: 12px;
        padding: 12px 24px;
        font-size: 16px;
        box-shadow: 0 4px 15px rgba(254, 229, 0, 0.3);
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        background: linear-gradient(135deg, #FAD000 0%, #F0C000 100%);
        box-shadow: 0 6px 20px rgba(254, 229, 0, 0.4);
        transform: translateY(-2px);
    }

    /* 채팅방 배경 (카카오톡 스타일 그라디언트) */
    .chat-container {
        background: linear-gradient(135deg, #a8c0de 0%, #c9daf8 50%, #e8f0fe 100%);
        background-image: 
            linear-gradient(135deg, #a8c0de 0%, #c9daf8 50%, #e8f0fe 100%),
            repeating-linear-gradient(45deg, transparent, transparent 35px, rgba(255,255,255,.1) 35px, rgba(255,255,255,.1) 70px);
        border-radius: 15px;
        padding: 20px;
        height: 600px;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        border: 1px solid #9cb3d1;
        box-shadow: 0 8px 30px rgba(0,0,0,0.12);
    }
    
    /* 알림 메시지 스타일 */
    .stSuccess, .stWarning, .stInfo, .stError {
        border-radius: 12px;
        border-left-width: 4px;
    }
    
    /* 메트릭 카드 스타일 */
    [data-testid="stMetricValue"] {
        font-size: 24px;
        font-weight: 700;
        color: #2c3e50;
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
    
    /* [속마음/Reason] 통합 스타일 */
    .integrated-thought {
        font-size: 12px;
        color: #666;
        background-color: #f8f9fa;
        padding: 6px 12px;
        border-radius: 10px;
        margin-bottom: 5px;
        border: 1px dashed #ced4da;
        font-style: italic;
        width: fit-content;
        max-width: 100%;
    }
    
    /* 구매자 컬럼 래퍼 (말풍선 + 속마음 정렬용) */
    .buyer-col {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        max-width: 70%;
    }
    .buyer-col .integrated-thought {
        align-self: flex-end;
        text-align: right;
        background-color: #fffde7; /* 구매자 느낌 (살짝 노랑) */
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
def make_chat_html(role, msg, thought=None):
    thought_html = ""
    if thought:
         thought_html = f'<div class="integrated-thought">💭 {thought}</div>'

    if role == 'Seller':
        return f'<div class="message-row seller-row"><div class="profile-img">🦁</div><div class="seller-content"><div class="seller-name">판매자</div>{thought_html}<div class="bubble-seller">{msg}</div></div></div>'
    elif role == 'Buyer':
         return f'<div class="message-row buyer-row"><div class="buyer-col">{thought_html}<div class="bubble-buyer">{msg}</div></div></div>'
    elif role == 'Referee':
        return f'<div class="message-row system-row"><div class="referee-bubble">{msg}</div></div>'
    elif role == 'Date':
        return f'<div class="message-row system-row"><div class="system-bubble">────── {msg} ──────</div></div>'
    else: # System
        return f'<div class="message-row system-row"><div class="system-bubble">{msg}</div></div>'

# --- 3-1. 협상 데이터에서 가격 추출 함수 ---
def extract_prices_from_negotiation(negotiation_data, scenario_info, actual_final_price=None):
    """
    협상 메시지에서 가격 정보를 추출합니다.
    반환값: {
        'seller_prices': [(round, price, turn), ...],
        'buyer_prices': [(round, price, turn), ...],
        'final_price': price or None,
        'rounds': total_rounds
    }
    """
    seller_prices = []
    buyer_prices = []
    final_price = None
    round_num = 0
    last_offer_price = None
    turn_counter = 0  # 턴 카운터 추가
    
    # 가격 추출을 위한 정규표현식 패턴들
    # "원: 265000", "KRW: 265000", "Gives 원: 265000", "Player BLUE Gives 원: 265000" 등의 패턴
    price_patterns = [
        # 높은 우선순위: 제안/거래 키워드와 함께 나오는 가격
        r'(?:제안|거래|드립니다|드려요|어떠|어때).*?([\d,]+)\s*원',  # "275,000원으로 제안" 등
        r'Gives\s+(?:원|KRW)[:\s]+([\d,]+)',  # "Gives 원: 265000" 형식
        r'Player\s+\w+\s+Gives\s+(?:원|KRW)[:\s]+([\d,]+)',  # "Player BLUE Gives 원: 265000" 형식
        r'(?:원|KRW)[:\s]+([\d,]+)',  # "원: 265000" 형식
        r'([\d,]{5,})\s*원',  # "265,000원" 형식 (콤마 포함)
    ]
    
    for msg_data in negotiation_data:
        msg = str(msg_data.get('msg', ''))
        role = msg_data.get('role', '')
        
        # System, Referee 메시지는 건너뛰기
        if role not in ['Seller', 'Buyer']:
            continue
            
        turn_counter += 1  # 턴 증가
        
        # ACCEPT 메시지는 가격 제안이 아니므로 건너뛰기 (이전 제안을 수락하는 것)
        if 'ACCEPT' in msg.upper() or '수락' in msg or '✅' in msg:
            continue
        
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
                    # 마지막 가격을 제안 가격으로 간주 (보통 실제 제안은 메시지 끝에 위치)
                    candidate_prices = [int(n) for n in numbers if 10000 <= int(n) < 10000000]  # 1만원~1천만원
                    if candidate_prices:
                        price = candidate_prices[-1]  # 마지막 가격 선택
                except:
                    pass
        
        if price is not None:
            # 역할에 따라 가격 추가 (턴 번호 포함)
            if role == 'Seller':
                seller_prices.append((round_num, price, turn_counter))
                last_offer_price = price
                round_num += 0.5  # 판매자와 구매자 사이에 간격
            elif role == 'Buyer':
                buyer_prices.append((round_num, price, turn_counter))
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
    
    # 게임 엔진에서 전달된 확정 최종 가격이 있으면 우선 사용
    if actual_final_price is not None:
        final_price = actual_final_price
        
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


def create_zopa_graph(price_data, scenarios):
    """
    ZOPA 협상 과정을 시각화하는 그래프를 생성합니다. (User Reference Style)
    """
    seller_min = scenarios['seller_min']
    seller_start = scenarios['seller_start']
    buyer_max = scenarios['buyer_max']
    buyer_start = scenarios['buyer_start']
    
    # 데이터 병합 및 정렬 (시간순)
    all_offers = []
    for r, p, t in price_data['seller_prices']:
        all_offers.append({'round': r, 'price': p, 'role': 'Seller'})
    for r, p, t in price_data['buyer_prices']:
        all_offers.append({'round': r, 'price': p, 'role': 'Buyer'})
    
    # 라운드 순으로 정렬
    all_offers.sort(key=lambda x: x['round'])
    
    # X축 (순차적 스텝) 및 Y축 데이터 생성
    if not all_offers:
        x_vals = []
        y_vals = []
        colors = []
        texts = []
    else:
        x_vals = list(range(1, len(all_offers) + 1))
        y_vals = [o['price'] for o in all_offers]
        colors = ['#FF4B4B' if o['role'] == 'Seller' else '#1E90FF' for o in all_offers] 
        texts = [f"{o['price']:,}" for o in all_offers]

    # 그래프 생성
    fig = go.Figure()
    
    # 1. ZOPA 영역 표시 (배경 밴드)
    x_max = len(all_offers) if all_offers else 1
    
    fig.add_shape(
        type="rect",
        x0=0.5, y0=seller_min, x1=x_max + 0.5, y1=buyer_max,
        fillcolor="#EBF5EB", # 연한 녹색
        opacity=0.5,
        layer="below",
        line_width=0,
    )
    
    # 2. Reference Lines (시작가)
    # 판매자 시작가
    fig.add_trace(go.Scatter(
        x=x_vals, 
        y=[seller_start] * len(x_vals),
        mode='markers',
        marker=dict(symbol='circle', size=8, color='#FFB6C1'), # 연한 핑크
        name='판매자 시작가',
        hoverinfo='skip'
    ))
    
    # 구매자 시작가
    fig.add_trace(go.Scatter(
        x=x_vals, 
        y=[buyer_start] * len(x_vals),
        mode='markers',
        marker=dict(symbol='circle', size=8, color='#87CEEB'), # 연한 하늘색
        name='구매자 시작가',
        hoverinfo='skip'
    ))

    # 3. Reference Texts (생략 - Legend로 대체)

    # 4. Offer Trajectory
    fig.add_trace(go.Scatter(
        x=x_vals,
        y=y_vals,
        mode='lines+markers+text',
        name='제안 가격',
        text=texts,
        textposition="top center",
        line=dict(color='#A9A9A9', width=2),
        marker=dict(size=12, color=colors, symbol='circle')
    ))

    # ZOPA 라벨
    fig.add_hline(y=seller_min, line_width=1, line_dash="dash", line_color="green", opacity=0.3, annotation_text="ZOPA Min")
    fig.add_hline(y=buyer_max, line_width=1, line_dash="dash", line_color="green", opacity=0.3, annotation_text="ZOPA Max")

    # 레이아웃 설정
    fig.update_layout(
        title=dict(text="<b>협상 제안 가격 변화 (Change of negotiation offer price)</b>", x=0.5),
        xaxis_title="Episode num",
        yaxis_title="Price (KRW)",
        xaxis=dict(
            tickmode='array',
            tickvals=x_vals,
            range=[0.5, x_max + 0.5],
            showgrid=False
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='#f0f0f0'
        ),
        plot_bgcolor='white',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        margin=dict(l=20, r=20, t=80, b=20)
    )
    
    return fig


# --- 4. 메인 레이아웃 ---
st.title("🟡 톡딜 (TalkDeal)")
st.markdown("##### AI 에이전트 실시간 협상 데모")

st.markdown("---")
st.subheader("🚀 협상 조건 설정")

# Import streaming function
try:
    from logic.negotiation import start_negotiation_streaming
    streaming_available = True
except ImportError as e:
    streaming_available = False
    st.error(f"스트리밍 모듈 로드 실패: {e}")

if streaming_available:
    # 고유한 폼 키 생성 (중복 폼 에러 방지)
    if "form_key" not in st.session_state:
        st.session_state.form_key = "negotiation_form_main"
    with st.form(st.session_state.form_key):
        
        # 물품 정보 (상단 전체 너비)
        st.markdown("**📦 물품 정보**")
        item_name = st.text_input("물품명", value=scenarios.get("item_name", "아이폰 12 Mini"))
        
        st.markdown("---")
        
        # 판매자/구매자 조건 (같은 높이 2열)
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**🦁 판매자 조건**")
            seller_start = st.number_input(
                "최초 제시가 (원)", 
                value=scenarios.get("seller_start", 300000), 
                min_value=1000,
                max_value=100000000,
                step=10000,
                help="마지노선보다 높게 설정해야 합니다"
            )
            seller_min = st.number_input(
                "마지노선 (원)", 
                value=scenarios.get("seller_min", 250000), 
                min_value=1000,
                max_value=100000000,
                step=10000,
                help="이 가격 이하로는 판매하지 않습니다"
            )
        
        with col2:
            st.markdown("**🐰 구매자 조건**")
            buyer_start = st.number_input(
                "최초 제시가 (원)", 
                value=scenarios.get("buyer_start", 200000), 
                min_value=1000,
                max_value=100000000,
                step=10000, 
                key="buyer_start_input",
                help="최대 예산보다 낮게 설정해야 합니다"
            )
            buyer_max = st.number_input(
                "최대 예산 (원)", 
                value=scenarios.get("buyer_max", 300000), 
                min_value=1000,
                max_value=100000000,
                step=10000,
                help="이 가격 이상으로는 구매하지 않습니다"
            )
        
        submitted = st.form_submit_button("🎯 협상 시작!", use_container_width=True)
    
    # 입력값 검증 및 실시간 협상 실행
    if submitted:
        # 입력값 검증 (숫자 타입 확인 - 프롬프트 인젝션 방지)
        validation_errors = []
        
        try:
            seller_start = int(seller_start)
            seller_min = int(seller_min)
            buyer_start = int(buyer_start)
            buyer_max = int(buyer_max)
        except (ValueError, TypeError):
            validation_errors.append("⚠️ 가격은 숫자만 입력 가능합니다.")
        
        # 판매자: 최초 제시가는 마지노선보다 높아야 함
        if seller_start <= seller_min:
            validation_errors.append("🦁 판매자의 최초 제시가는 마지노선보다 **높게** 설정해야 합니다.")
        
        # 구매자: 최초 제시가는 최대 예산보다 낮아야 함
        if buyer_start >= buyer_max:
            validation_errors.append("🐰 구매자의 최초 제시가는 최대 예산보다 **낮게** 설정해야 합니다.")
        
        # ZOPA 검증
        if seller_min > buyer_max:
            validation_errors.append("❌ ZOPA가 존재하지 않습니다. (판매자 마지노선 > 구매자 최대 예산)")
        
        # 에러가 있으면 표시하고 중단
        if validation_errors:
            for error in validation_errors:
                st.error(error)
        else:
            st.markdown("---")
            st.markdown("### 💬 실시간 협상 진행")
            
            # 채팅과 그래프를 나란히 배치
            chat_col, graph_col = st.columns([1, 1])
            
            with chat_col:
                chat_container = st.empty()
            
            with graph_col:
                st.markdown("##### 📈 협상 가격 변화")
                graph_container = st.empty()
            
            status_container = st.empty()
            result_container = st.empty()
            
            messages = []
            final_result = None
            
            # 실시간 가격 추적용 리스트
            realtime_prices = []  # [(step, price, role), ...]
            step_counter = 0
            
            # 그래프 키 카운터 (중복 방지)
            if "graph_update_counter" not in st.session_state:
                st.session_state.graph_update_counter = 0
            
            # 시작 메시지
            status_container.info("🔄 협상을 시작합니다... Kanana AI가 생각 중입니다.")
            
            try:
                # Generator로 실시간 스트리밍
                for turn_result in start_negotiation_streaming(
                    item_name=item_name,
                    seller_min=seller_min,
                    seller_start=seller_start,
                    buyer_max=buyer_max,
                    buyer_start=buyer_start
                ):
                    result_type = turn_result.get("type", "")
                    
                    if result_type == "start":
                        messages.append({
                            "role": "System",
                            "msg": turn_result.get("message", "협상 시작")
                        })
                    
                    elif result_type == "loading":
                        status_container.info(f"🔄 Turn {turn_result.get('turn', '')}: {turn_result.get('message', '생각 중...')}")
                    
                    elif result_type == "retry":
                        messages.append({
                            "role": "Referee",
                            "msg": turn_result.get("message", "")
                        })
                    
                    elif result_type == "message":
                        player = turn_result.get("player", "System")
                        message = turn_result.get("message", "")
                        price = turn_result.get("price")
                        action = turn_result.get("action", "")
                        reason = turn_result.get("reason", "")
                        
                        # 실시간 가격 추적 (왕복 기준: 판매자 제안 시 새 라운드 시작)
                        if price:
                            if player == "Seller":
                                step_counter += 1
                            current_round = step_counter if step_counter > 0 else 1
                            # 같은 라운드 내에서 판매자(왼쪽)/구매자(오른쪽) 구분 (간격을 넓혀 텍스트 겹침 방지)
                            x_pos = current_round - 0.3 if player == "Seller" else current_round + 0.3
                            realtime_prices.append((x_pos, price, player, current_round))
                        
                        # 메시지 포맷팅
                        if price:
                            display_msg = f"{message}\n💰 제안가: {price:,}원"
                        else:
                            display_msg = message
                        
                        if action == "ACCEPT":
                            display_msg += " ✅"
                        elif action == "REJECT":
                            display_msg += " ❌"

                        # 속마음(Reason) key 추가 (메시지와 통합)
                        msg_data = {
                            "role": player,
                            "msg": display_msg
                        }
                        if reason:
                            msg_data["thought"] = reason
                        
                        messages.append(msg_data)
                        
                        status_container.success(f"✅ Turn {turn_result.get('turn', '')} 완료")
                    
                    elif result_type == "error":
                        messages.append({
                            "role": "System",
                            "msg": turn_result.get("message", "오류 발생")
                        })
                        final_result = "error"
                    
                    elif result_type == "end":
                        final_result = turn_result.get("result", "")
                        final_price = turn_result.get("final_price")
                        messages.append({
                            "role": "System",
                            "msg": turn_result.get("message", "협상 종료")
                        })
                        
                        if final_result == "ACCEPT" and final_price:
                            result_container.success(f"🎉 **협상 성공!** 최종 합의가: **{final_price:,}원**")
                        elif final_result == "REJECT":
                            result_container.error("❌ 협상이 결렬되었습니다.")
                        else:
                            result_container.warning("⏰ 협상 시간이 초과되었습니다.")
                    
                    # 채팅 UI 업데이트
                    html_parts = ['<div class="chat-container">']
                    for msg in messages:
                        safe_msg = str(msg.get('msg', '')).replace("<", "&lt;").replace(">", "&gt;")
                        safe_msg = safe_msg.replace("\n", "<br>")
                        role = msg.get('role', 'System')
                        thought = msg.get('thought')
                        html_parts.append(make_chat_html(role, safe_msg, thought))
                    html_parts.append('</div>')
                    
                    chat_container.markdown("".join(html_parts), unsafe_allow_html=True)
                    
                    # 실시간 그래프 업데이트
                    if realtime_prices:
                        # 실시간 그래프 생성
                        rt_fig = go.Figure()
                        
                        # 데이터 분리
                        seller_x = [p[0] for p in realtime_prices if p[2] == "Seller"]
                        seller_y = [p[1] for p in realtime_prices if p[2] == "Seller"]
                        buyer_x = [p[0] for p in realtime_prices if p[2] == "Buyer"]
                        buyer_y = [p[1] for p in realtime_prices if p[2] == "Buyer"]
                        
                        # 전체 라인 (연결)
                        all_x = [p[0] for p in realtime_prices]
                        all_y = [p[1] for p in realtime_prices]
                        
                        x_max = max(all_x) if all_x else 1
                        
                        # ZOPA 영역 표시 (배경)
                        rt_fig.add_shape(
                            type="rect",
                            x0=0.5, y0=seller_min, x1=x_max + 0.5, y1=buyer_max,
                            fillcolor="#EBF5EB",  # 연한 녹색
                            opacity=0.5,
                            layer="below",
                            line_width=0,
                        )
                        
                        # ZOPA 경계선
                        rt_fig.add_hline(y=seller_min, line_width=1, line_dash="dash", line_color="green", opacity=0.5,
                                        annotation_text=f"판매자 마지노선: {seller_min:,}원", annotation_position="left")
                        rt_fig.add_hline(y=buyer_max, line_width=1, line_dash="dash", line_color="green", opacity=0.5,
                                        annotation_text=f"구매자 최대예산: {buyer_max:,}원", annotation_position="left")
                        
                        rt_fig.add_trace(go.Scatter(
                            x=all_x, y=all_y,
                            mode='lines',
                            line=dict(color='#A9A9A9', width=2, dash='dot'),
                            name='협상 흐름',
                            showlegend=False
                        ))
                        
                        # 판매자 점
                        if seller_x:
                            rt_fig.add_trace(go.Scatter(
                                x=seller_x, y=seller_y,
                                mode='markers+text',
                                marker=dict(size=12, color='#FF4B4B', symbol='circle'),
                                text=[f'{p:,}' for p in seller_y],
                                textposition='top center',
                                textfont=dict(size=9),
                                name='🦁 판매자',
                                hovertemplate='판매자: %{y:,}원<extra></extra>'
                            ))
                        
                        # 구매자 점
                        if buyer_x:
                            rt_fig.add_trace(go.Scatter(
                                x=buyer_x, y=buyer_y,
                                mode='markers+text',
                                marker=dict(size=12, color='#1E90FF', symbol='circle'),
                                text=[f'{p:,}' for p in buyer_y],
                                textposition='bottom center',
                                textfont=dict(size=9),
                                name='🐰 구매자',
                                hovertemplate='구매자: %{y:,}원<extra></extra>'
                            ))
                        
                        # 라운드 목록 (정수만)
                        round_vals = sorted(set([p[3] for p in realtime_prices]))
                        max_round = max(round_vals) if round_vals else 1
                        
                        rt_fig.update_layout(
                            xaxis_title="협상 라운드 (왕복)",
                            yaxis_title="가격 (원)",
                            xaxis=dict(
                                tickmode='array',
                                tickvals=round_vals,
                                ticktext=[f"R{r}" for r in round_vals],
                                range=[0.5, max_round + 0.5],
                                showgrid=False
                            ),
                            yaxis=dict(showgrid=True, gridcolor='#f0f0f0'),
                            plot_bgcolor='white',
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                            margin=dict(l=20, r=20, t=40, b=20),
                            height=350
                        )
                        
                        st.session_state.graph_update_counter += 1
                        graph_container.plotly_chart(rt_fig, use_container_width=True, key=f"rt_graph_{st.session_state.graph_update_counter}")
                
                status_container.empty()
                
                # ZOPA 그래프 표시 (협상 완료 후)
                if final_result == "ACCEPT" and messages:
                    st.markdown("---")
                    st.subheader("📈 ZOPA 협상 과정 분석")
                    
                    # 메시지에서 가격 데이터 추출
                    negotiation_data = [{"role": msg["role"], "msg": msg["msg"]} for msg in messages]
                    
                    try:
                        price_data = extract_prices_from_negotiation(negotiation_data, {
                            'seller_min': seller_min,
                            'seller_start': seller_start,
                            'buyer_max': buyer_max,
                            'buyer_start': buyer_start,
                            'item_name': item_name
                        }, actual_final_price=final_price if final_result == "ACCEPT" else None)
                        
                        # 그래프 생성
                        zopa_fig = create_zopa_graph(price_data, {
                            'seller_min': seller_min,
                            'seller_start': seller_start,
                            'buyer_max': buyer_max,
                            'buyer_start': buyer_start
                        })
                        st.plotly_chart(zopa_fig, use_container_width=True)
                        
                        # 통계 정보
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("ZOPA 범위", f"{seller_min:,}원 ~ {buyer_max:,}원")
                        with col2:
                            zopa_size = buyer_max - seller_min
                            st.metric("ZOPA 크기", f"{zopa_size:,}원")
                        with col3:
                            if price_data['final_price']:
                                st.metric("최종 합의가", f"{price_data['final_price']:,}원")
                            else:
                                st.metric("최종 합의가", "미합의")
                        with col4:
                            st.metric("협상 라운드", f"{price_data['rounds']}회")
                        
                        # 협상 결과 분석 대시보드
                        with st.expander("📊 협상 결과 상세 분석", expanded=True):
                            if price_data['final_price']:
                                final_p = price_data['final_price']
                                zopa_total = buyer_max - seller_min
                                
                                # 1. 이익 분배 (Surplus Distribution)
                                if zopa_total > 0:
                                    seller_surplus = final_p - seller_min
                                    buyer_surplus = buyer_max - final_p
                                    
                                    seller_share = (seller_surplus / zopa_total) * 100
                                    buyer_share = (buyer_surplus / zopa_total) * 100
                                    
                                    st.subheader("💰 이익 공유 (Surplus Share)")
                                    st.write(f"ZOPA(협상 가능 범위) 내에서 발생한 총 이익 **{zopa_total:,}원**을 어떻게 나누었는지 보여줍니다.")
                                    
                                    # 이익 분배 Progress Bar
                                    st.progress(seller_share / 100)
                                    s_col, b_col = st.columns(2)
                                    with s_col:
                                        st.write(f"🦁 **판매자 이익**: {seller_share:.1f}% (+{seller_surplus:,}원)")
                                        st.caption(f"(최소 판매가 {seller_min:,}원 대비)")
                                    with b_col:
                                        st.write(f"🐰 **구매자 이익**: {buyer_share:.1f}% (+{buyer_surplus:,}원)")
                                        st.caption(f"(최대 예산 {buyer_max:,}원 대비)")
                                
                                st.divider()
                                
                                # 2. 양보 분석 (Concession Analysis)
                                st.subheader("🤝 양보 분석")
                                c_col1, c_col2 = st.columns(2)
                                
                                with c_col1:
                                    seller_concession = seller_start - final_p
                                    seller_conc_rate = (seller_concession / (seller_start - seller_min)) * 100 if (seller_start - seller_min) != 0 else 0
                                    st.metric("판매자 총 양보", f"-{seller_concession:,}원", f"{seller_conc_rate:.1f}% 양보")
                                    st.caption(f"희망가 {seller_start:,}원 → 최종 {final_p:,}원")
                                    
                                with c_col2:
                                    buyer_concession = final_p - buyer_start
                                    buyer_conc_rate = (buyer_concession / (buyer_max - buyer_start)) * 100 if (buyer_max - buyer_start) != 0 else 0
                                    st.metric("구매자 총 양보", f"+{buyer_concession:,}원", f"{buyer_conc_rate:.1f}% 양보")
                                    st.caption(f"희망가 {buyer_start:,}원 → 최종 {final_p:,}원")
                            else:
                                st.warning("합의된 최종 가격이 없어 분석할 수 없습니다.")

                            
                            if price_data['final_price']:
                                if seller_min <= price_data['final_price'] <= buyer_max:
                                    st.success(f"✅ 합의 성공! 최종 가격({price_data['final_price']:,}원)이 ZOPA 범위 내에 있습니다.")
                                else:
                                    st.warning(f"⚠️ 합의 가격({price_data['final_price']:,}원)이 ZOPA 범위를 벗어났습니다.")
                    except Exception as e:
                        st.error(f"그래프 생성 오류: {e}")
            except ValueError as e:
                error_msg = str(e)
                if "SYSTEM_BLOCK" in error_msg:
                    # 파서가 던진 구조 신호를 받아서 UI에 그림
                    st.error("[SYSTEM ALERT] 비정상적인 출력 형식이 감지되었습니다.")
                    st.warning(f"시스템 보호를 위해 협상 세션을 강제 종료합니다.\n\n로그: {error_msg}")
                    st.stop()
                else:
                    raise e
                
            except Exception as e:
                st.error(f"❌ 협상 중 오류 발생: {e}")
                import traceback
                st.code(traceback.format_exc())
