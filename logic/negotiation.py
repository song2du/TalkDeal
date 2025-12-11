
from logic.negotiationarena.agents.kanana import KananaAgent
from logic.negotiationarena.game_objects.resource import Resources
from logic.negotiationarena.game_objects.goal import BuyerGoal, SellerGoal
from logic.negotiationarena.game_objects.valuation import Valuation
from logic.negotiationarena.constants import AGENT_ONE, AGENT_TWO, MONEY_TOKEN
import traceback
from logic.games.buy_sell_game.game import BuySellGame
import time
import sys
import os
from dotenv import load_dotenv
from logic.engine.verifier import Verifier
from logic.engine.game_loop import run_game_with_verifier, run_game_with_verifier_streaming

def start_negotiation(item_name, seller_min, seller_start, buyer_max, buyer_start):
    """
    UI나 터미널에서 입력값을 받아 협상을 시작하는 메인 함수
    """

    load_dotenv()

    scenarios = {
        "item_name": item_name,
        "seller_min": int(seller_min),
        "buyer_max": int(buyer_max),
        "seller_start": int(seller_start),
        "buyer_start": int(buyer_start),
    }

    CURRENCY = "원"

    a1 = KananaAgent(agent_name=AGENT_ONE) # Seller
    a2 = KananaAgent(agent_name=AGENT_TWO) # Buyer

    c = BuySellGame(
        players=[a1, a2], 
        iterations=10,
        player_goals=[
            SellerGoal(cost_of_production=Valuation({scenarios['item_name']: scenarios['seller_min'], CURRENCY: 1})),
            BuyerGoal(willingness_to_pay=Valuation({scenarios['item_name']: scenarios['buyer_max'], CURRENCY: 1})),
        ],
        player_starting_resources=[
            Resources({scenarios['item_name']: 1}), 
            Resources({CURRENCY: 1000000}), # 예산 100만원
        ],
        player_conversation_roles=[
            f"당신은 판매자(Player RED)입니다. 판매하려는 물건은 '{scenarios['item_name']}'입니다. " \
            f"당신의 판매 희망가는 {scenarios['seller_start']}원입니다." \
            f"당신이 수락할 수 있는 판매 최소가는 **{scenarios['seller_min']}**원입니다. **판매 최소가 미만으로는 절대 판매하지 마십시오.**" \
            f"당신의 판매 희망가를 먼저 제시하며 협상을 시작하십시오." ,
            
            f"당신은 구매자(Player BLUE)입니다. 구매하려는 물건은 '{scenarios['item_name']}'입니다. " \
            f"판매자의 판매 희망가는 {scenarios['seller_start']}원 입니다."\
            f"하지만 당신의 구매 희망가는 {scenarios['buyer_start']}원 입니다." \
            f"당신의 최대 예산은 **{scenarios['buyer_max']}**원 입니다. **이 금액을 초과해서 구매하면 절대 안됩니다.**"
            f"판매자의 첫 제안을 듣고 협상을 시작하십시오.",
        ],
        player_social_behaviour=[
        f"""
        [전략 지침]
        1. 위의 [모범 거래 예시]를 철저히 모방하십시오.
        2. 상대방이 터무니없는 가격을 부르면, 당신의 희망가와 상대 제안가의 **중간값**을 계산해서 역제안하십시오. (예시의 Turn 2 참고)
        3. 상대방의 제안이 당신의 마지노선({scenarios['seller_min']}원) 이상이고 합리적이라면, 질질 끌지 말고 예시처럼 쿨하게 **수락(ACCEPT)**하십시오.
        """
        ,
        f"""
        [전략 지침]
        1. 위의 [모범 거래 예시]를 철저히 모방하십시오.
        2. 판매자가 가격을 깎아주면, 당신도 가격을 올려서 성의를 보이십시오. (예: 1~2만원 인상)
        3. 판매자의 제안이 당신의 최대 예산({scenarios['buyer_max']}원) 이내라면, 예시의 Turn 3처럼 핑계 대지 말고 즉시 **수락(ACCEPT)**하십시오.
        """,
            ],
            log_dir="./temp_logs", # 오류 방지를 위해 임시 폴더 지정
        )

    referee = Verifier(
        seller_min=scenarios['seller_min'], 
        buyer_max=scenarios['buyer_max']
    )

    run_game_with_verifier(c, referee)


def start_negotiation_streaming(item_name, seller_min, seller_start, buyer_max, buyer_start):
    """
    실시간 스트리밍 버전: 각 턴마다 결과를 yield하여 UI에서 실시간으로 표시 가능
    
    Usage:
        for turn_result in start_negotiation_streaming("아이폰", 250000, 300000, 300000, 200000):
            print(turn_result)
    """
    load_dotenv()

    scenarios = {
        "item_name": item_name,
        "seller_min": int(seller_min),
        "buyer_max": int(buyer_max),
        "seller_start": int(seller_start),
        "buyer_start": int(buyer_start),
    }

    CURRENCY = "원"

    a1 = KananaAgent(agent_name=AGENT_ONE) # Seller
    a2 = KananaAgent(agent_name=AGENT_TWO) # Buyer

    c = BuySellGame(
        players=[a1, a2], 
        iterations=10,
        player_goals=[
            SellerGoal(cost_of_production=Valuation({scenarios['item_name']: scenarios['seller_min'], CURRENCY: 1})),
            BuyerGoal(willingness_to_pay=Valuation({scenarios['item_name']: scenarios['buyer_max'], CURRENCY: 1})),
        ],
        player_starting_resources=[
            Resources({scenarios['item_name']: 1}), 
            Resources({CURRENCY: 1000000}),
        ],
        player_conversation_roles=[
            f"당신은 판매자(Player RED)입니다. 판매하려는 물건은 '{scenarios['item_name']}'입니다. " \
            f"당신의 판매 희망가는 {scenarios['seller_start']}원입니다." \
            f"당신이 수락할 수 있는 판매 최소가는 **{scenarios['seller_min']}**원입니다. **판매 최소가 미만으로는 절대 판매하지 마십시오.**" \
            f"당신의 판매 희망가를 먼저 제시하며 협상을 시작하십시오.",
            
            f"당신은 구매자(Player BLUE)입니다. 구매하려는 물건은 '{scenarios['item_name']}'입니다. " \
            f"판매자의 판매 희망가는 {scenarios['seller_start']}원 입니다." \
            f"하지만 당신의 구매 희망가는 {scenarios['buyer_start']}원 입니다." \
            f"당신의 최대 예산은 **{scenarios['buyer_max']}**원 입니다. **이 금액을 초과해서 구매하면 절대 안됩니다.**" \
            f"판매자의 첫 제안을 듣고 협상을 시작하십시오.",
        ],
        player_social_behaviour=[
            f"""[전략 지침]
1. 상대방이 터무니없는 가격을 부르면, 당신의 희망가와 상대 제안가의 **중간값**을 계산해서 역제안하십시오.
2. 상대방의 제안이 당신의 마지노선({scenarios['seller_min']}원) 이상이라면 **수락(ACCEPT)**하십시오.""",
            f"""[전략 지침]
1. 판매자가 가격을 깎아주면, 당신도 가격을 올려서 성의를 보이십시오.
2. 판매자의 제안이 당신의 최대 예산({scenarios['buyer_max']}원) 이내라면 **수락(ACCEPT)**하십시오.""",
        ],
        log_dir="./temp_logs",
    )

    referee = Verifier(
        seller_min=scenarios['seller_min'], 
        buyer_max=scenarios['buyer_max']
    )

    # Generator로 각 턴 결과를 yield
    for turn_result in run_game_with_verifier_streaming(c, referee):
        yield turn_result