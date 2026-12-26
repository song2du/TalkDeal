"""Entry points: turn the two users' conditions into a negotiation between two Kanana agents."""
from dotenv import load_dotenv

from logic.engine.game_loop import run_game_with_verifier, run_game_with_verifier_streaming
from logic.engine.verifier import Verifier
from logic.games.buy_sell_game.game import BuySellGame
from logic.negotiationarena.agents.kanana import KananaAgent
from logic.negotiationarena.constants import AGENT_ONE, AGENT_TWO, MONEY_TOKEN
from logic.negotiationarena.game_objects.goal import BuyerGoal, SellerGoal
from logic.negotiationarena.game_objects.resource import Resources
from logic.negotiationarena.game_objects.valuation import Valuation

MAX_TURNS = 10
BUYER_WALLET = 1_000_000  # 구매자 에이전트에게 알려주는 보유 금액
LOG_DIR = "./temp_logs"

# 실험(노트북, 터미널)에서 쓴 전략 지침: 시스템 프롬프트의 모범 거래 예시를 참조함
SELLER_STRATEGY = """
[전략 지침]
1. 위의 [모범 거래 예시]를 철저히 모방하십시오.
2. 상대방이 터무니없는 가격을 부르면, 당신의 희망가와 상대 제안가의 **중간값**을 계산해서 역제안하십시오. (예시의 Turn 2 참고)
3. 상대방의 제안이 당신의 마지노선({seller_min}원) 이상이고 합리적이라면, 질질 끌지 말고 예시처럼 쿨하게 **수락(ACCEPT)**하십시오.
"""
BUYER_STRATEGY = """
[전략 지침]
1. 위의 [모범 거래 예시]를 철저히 모방하십시오.
2. 판매자가 가격을 깎아주면, 당신도 가격을 올려서 성의를 보이십시오. (예: 1~2만원 인상)
3. 판매자의 제안이 당신의 최대 예산({buyer_max}원) 이내라면, 예시의 Turn 3처럼 핑계 대지 말고 즉시 **수락(ACCEPT)**하십시오.
"""

# 웹 데모에서 쓰는 더 짧은 전략 지침
SELLER_STRATEGY_DEMO = """[전략 지침]
1. 상대방이 터무니없는 가격을 부르면, 당신의 희망가와 상대 제안가의 **중간값**을 계산해서 역제안하십시오.
2. 상대방의 제안이 당신의 마지노선({seller_min}원) 이상이라면 **수락(ACCEPT)**하십시오."""
BUYER_STRATEGY_DEMO = """[전략 지침]
1. 판매자가 가격을 깎아주면, 당신도 가격을 올려서 성의를 보이십시오.
2. 판매자의 제안이 당신의 최대 예산({buyer_max}원) 이내라면 **수락(ACCEPT)**하십시오."""


def build_negotiation(
    item_name,
    seller_min,
    seller_start,
    buyer_max,
    buyer_start,
    seller_strategy=SELLER_STRATEGY,
    buyer_strategy=BUYER_STRATEGY,
):
    """Create the game (seller agent, buyer agent, Korean prompts) and its verifier.

    :param seller_min: 판매자의 마지노선. 구매자 측에는 절대 전달되지 않음
    :param seller_start: 판매자의 최초 제시가
    :param buyer_max: 구매자의 최대 예산. 판매자 측에는 절대 전달되지 않음
    :param buyer_start: 구매자의 최초 제시가
    """
    load_dotenv()

    seller_min, seller_start = int(seller_min), int(seller_start)
    buyer_max, buyer_start = int(buyer_max), int(buyer_start)

    seller_role = (
        f"당신은 판매자(Player RED)입니다. 판매하려는 물건은 '{item_name}'입니다. "
        f"당신의 판매 희망가는 {seller_start}원입니다."
        f"당신이 수락할 수 있는 판매 최소가는 **{seller_min}**원입니다. **판매 최소가 미만으로는 절대 판매하지 마십시오.**"
        f"당신의 판매 희망가를 먼저 제시하며 협상을 시작하십시오."
    )
    buyer_role = (
        f"당신은 구매자(Player BLUE)입니다. 구매하려는 물건은 '{item_name}'입니다. "
        f"판매자의 판매 희망가는 {seller_start}원 입니다."
        f"하지만 당신의 구매 희망가는 {buyer_start}원 입니다."
        f"당신의 최대 예산은 **{buyer_max}**원 입니다. **이 금액을 초과해서 구매하면 절대 안됩니다.**"
        f"판매자의 첫 제안을 듣고 협상을 시작하십시오."
    )

    game = BuySellGame(
        players=[
            KananaAgent(agent_name=AGENT_ONE),  # 판매자
            KananaAgent(agent_name=AGENT_TWO),  # 구매자
        ],
        iterations=MAX_TURNS,
        player_goals=[
            SellerGoal(cost_of_production=Valuation({item_name: seller_min, MONEY_TOKEN: 1})),
            BuyerGoal(willingness_to_pay=Valuation({item_name: buyer_max, MONEY_TOKEN: 1})),
        ],
        player_starting_resources=[
            Resources({item_name: 1}),
            Resources({MONEY_TOKEN: BUYER_WALLET}),
        ],
        player_conversation_roles=[seller_role, buyer_role],
        player_social_behaviour=[
            seller_strategy.format(seller_min=seller_min),
            buyer_strategy.format(buyer_max=buyer_max),
        ],
        log_dir=LOG_DIR,
    )
    verifier = Verifier(seller_min=seller_min, buyer_max=buyer_max)

    return game, verifier


def start_negotiation(item_name, seller_min, seller_start, buyer_max, buyer_start):
    """Run a whole negotiation, printing each turn. Returns the final event."""
    game, verifier = build_negotiation(item_name, seller_min, seller_start, buyer_max, buyer_start)
    return run_game_with_verifier(game, verifier)


def start_negotiation_streaming(item_name, seller_min, seller_start, buyer_max, buyer_start):
    """Run a negotiation as a generator that yields one event per step, for the web demo.

    Usage:
        for event in start_negotiation_streaming("아이폰", 250000, 300000, 300000, 200000):
            print(event)
    """
    game, verifier = build_negotiation(
        item_name,
        seller_min,
        seller_start,
        buyer_max,
        buyer_start,
        seller_strategy=SELLER_STRATEGY_DEMO,
        buyer_strategy=BUYER_STRATEGY_DEMO,
    )
    yield from run_game_with_verifier_streaming(game, verifier)
