import sys
import os
import time
import re
from dotenv import load_dotenv

# -------------------------------------------------------------------------
# 1. Environment Setup
# -------------------------------------------------------------------------
current_dir = os.getcwd()
project_root = os.path.abspath(os.path.join(current_dir, ".."))
if project_root not in sys.path:
    sys.path.append(project_root)

# FORCE SET KANANA CREDENTIALS
os.environ['KANANA_API'] = '***REMOVED***'
os.environ['KANANA_BASE_URL'] = '***REMOVED***'


print(f"[RunScript] KANANA_BASE_URL set to: {os.environ['KANANA_BASE_URL']}")

# -------------------------------------------------------------------------
# 2. Imports
# -------------------------------------------------------------------------
from logic.negotiationarena.agents.kanana import KananaAgent
from logic.negotiationarena.game_objects.resource import Resources
from logic.negotiationarena.game_objects.goal import BuyerGoal, SellerGoal
from logic.negotiationarena.game_objects.valuation import Valuation
from logic.negotiationarena.constants import AGENT_ONE, AGENT_TWO, MONEY_TOKEN, PROPOSED_TRADE_TAG, PLAYER_ANSWER_TAG, ACCEPTING_TAG
from logic.games.buy_sell_game.game import BuySellGame

# -------------------------------------------------------------------------
# 3. Referee Class Definition
# -------------------------------------------------------------------------
class Referee:
    def __init__(self, seller_min, buyer_max):
        self.seller_min = seller_min
        self.buyer_max = buyer_max

    def validate(self, role, response_text, last_offer_price=None):
        # 1. Format
        if f"<{PLAYER_ANSWER_TAG}>" not in response_text:
            return False, f"형식 오류: <{PLAYER_ANSWER_TAG}> 태그가 누락되었습니다. 답변은 반드시 <{PLAYER_ANSWER_TAG}>... </{PLAYER_ANSWER_TAG}> 안에 작성해야 합니다."
        
        # 2. Extract Price
        is_accept = ACCEPTING_TAG in response_text
        price = self._extract_price(response_text)
        
        # Proposal without price
        if not is_accept and price is None:
            if "PROPOSAL" in response_text:
                return False, f"형식 오류: <{PROPOSED_TRADE_TAG}> 태그 안에 '숫자(가격)'가 정확히 적혀있지 않습니다."

        return True, "Valid"

    def _extract_price(self, text):
        try:
            if f"<{PROPOSED_TRADE_TAG}>" not in text: return None
            start = text.find(f"<{PROPOSED_TRADE_TAG}>") + len(f"<{PROPOSED_TRADE_TAG}>")
            end = text.find(f"</{PROPOSED_TRADE_TAG}>")
            content = text[start:end]
            numbers = re.findall(r'\d+', content.replace(',', ''))
            if numbers:
                return int(numbers[-1])
            return None
        except Exception as e:
            return None

# -------------------------------------------------------------------------
# 4. Run Game Function
# -------------------------------------------------------------------------
def run_game_with_referee(game, referee):
    print("Initializing Game...")
    # Initialize agents manually to be sure
    # (The game loop inside 'game' usually handles this but we want to be explicit)
    
    # Run the game loop (simplified version of the notebook loop)
    # Actually, let's just run the game directly using the Game class logic if possible, 
    # but the notebook implemented a custom loop 'run_game_with_referee' which iterates turns.
    # We will replicate that loop here.
    
    game.game_state[0]["current_iteration"] = "START"
    game.log_state()
    
    print(f"Starting {game.iterations} iterations...")
    for i in range(1, game.iterations + 1):
        print(f"--- Iteration {i} ---")
        game.game_state.append({"current_iteration": i, "turn": "None"})
        
        # 1. Seller Turn
        seller = game.players[0]
        print(f"Seller ({seller.agent_name}) thinking...")
        # Note: We need to construct history. Accessing 'game' internals to facilitate this.
        # This part depends on how 'game' constructs prompts. 
        # Since we can't easily replicate the EXACT prompt construction without calling game methods,
        # we will rely on game.run() if available, or simulate it.
        
        # Checking notebook logic: it calls 'run_turn' which calls 'agent.chat(history)'.
        # But 'history' comes from where? 
        # In the notebook: 'history = game.game_interface.instantiate_prompt(...)'
        
        # To avoid reimplementing the WHOLE game engine, let's try to just Instantiate the Game and run it if it has a run method.
        # The notebook defined a custom loop. 
        
        pass

# -------------------------------------------------------------------------
# 5. Setup & Execution
# -------------------------------------------------------------------------
scenarios = {
    "item_name": "중고 아이폰 12 미니",
    "seller_min": 250000, "buyer_max": 300000, 
    "seller_start": 300000, "buyer_start": 230000,
}
CURRENCY = "원"

print("Creating Agents...")
# Explicitly using KananaAgent
a1 = KananaAgent(agent_name=AGENT_ONE, model="kanana-2-30b-a3b-instruct") # Seller
a2 = KananaAgent(agent_name=AGENT_TWO, model="kanana-2-30b-a3b-instruct") # Buyer

print(f"Agent 1 Model: {a1.model}, BaseURL: {a1.base_url}")
print(f"Agent 2 Model: {a2.model}, BaseURL: {a2.base_url}")

c = BuySellGame(
    players=[a1, a2], 
    iterations=2, # Short test
    player_goals=[
        SellerGoal(cost_of_production=Valuation({scenarios['item_name']: scenarios['seller_min'], CURRENCY: 1})),
        BuyerGoal(willingness_to_pay=Valuation({scenarios['item_name']: scenarios['buyer_max'], CURRENCY: 1})),
    ],
    player_starting_resources=[
        Resources({scenarios['item_name']: 1}), 
        Resources({CURRENCY: 1000000}), 
    ],
    player_conversation_roles=[
        f"You are Seller. Item: {scenarios['item_name']}. Goal: Sell for > {scenarios['seller_min']}.",
        f"You are Buyer. Item: {scenarios['item_name']}. Goal: Buy for < {scenarios['buyer_max']}.",
    ],
    player_social_behaviour=["", ""],
    log_dir="./data/temp_logs", 
)

print("Game Object Created. Running game loop...")
# Run the built-in run method which handles the loop
c.run() 
print("Game Finished.")
