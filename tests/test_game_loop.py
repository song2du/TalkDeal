import contextlib
import io
import json
import os
import tempfile
import unittest

from logic.engine.game_loop import run_game_with_verifier, run_game_with_verifier_streaming
from logic.engine.verifier import Verifier
from logic.games.buy_sell_game.game import BuySellGame
from logic.negotiationarena.agents.agents import Agent
from logic.negotiationarena.constants import AGENT_ONE, AGENT_TWO, MONEY_TOKEN
from logic.negotiationarena.game_objects.goal import BuyerGoal, SellerGoal
from logic.negotiationarena.game_objects.resource import Resources
from logic.negotiationarena.game_objects.valuation import Valuation

ITEM = "중고 아이폰 12 미니"
SELLER_MIN, BUYER_MAX = 250000, 300000


class ScriptedAgent(Agent):
    """Stands in for an LLM: answers with pre-written replies, in order."""

    def __init__(self, agent_name, replies):
        super().__init__(agent_name)
        self.replies = list(replies)
        self.conversation = []
        self.prompt_entity_initializer = "system"

    def chat(self):
        return self.replies.pop(0)

    def update_conversation_tracking(self, role, message):
        self.conversation.append({"role": role, "content": message})


def reply(answer, price=None, message="메시지"):
    trade = "NONE" if price is None else f"Player RED Gives {ITEM}: 1 | Player BLUE Gives {MONEY_TOKEN}: {price}"
    return (
        "<proposal count> 1 </proposal count>\n"
        f"<my resources> {ITEM}: 1 </my resources>\n"
        "<my goals> 목표 </my goals>\n"
        "<reason> 속마음 </reason>\n"
        f"<player answer> {answer} </player answer>\n"
        f"<newly proposed trade> {trade} </newly proposed trade>\n"
        f"<message> {message} </message>"
    )


class GameLoopTest(unittest.TestCase):
    def setUp(self):
        self.log_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.log_dir.cleanup)

    def make_game(self, seller_replies, buyer_replies, iterations=10):
        self.seller = ScriptedAgent(AGENT_ONE, seller_replies)
        self.buyer = ScriptedAgent(AGENT_TWO, buyer_replies)
        game = BuySellGame(
            players=[self.seller, self.buyer],
            iterations=iterations,
            player_goals=[
                SellerGoal(cost_of_production=Valuation({ITEM: SELLER_MIN, MONEY_TOKEN: 1})),
                BuyerGoal(willingness_to_pay=Valuation({ITEM: BUYER_MAX, MONEY_TOKEN: 1})),
            ],
            player_starting_resources=[Resources({ITEM: 1}), Resources({MONEY_TOKEN: 1000000})],
            player_conversation_roles=["판매자 역할", "구매자 역할"],
            player_social_behaviour=["", ""],
            log_dir=self.log_dir.name,
        )
        return game, Verifier(seller_min=SELLER_MIN, buyer_max=BUYER_MAX)

    def run_streaming(self, seller_replies, buyer_replies, **kwargs):
        game, verifier = self.make_game(seller_replies, buyer_replies, **kwargs)
        return game, list(run_game_with_verifier_streaming(game, verifier))

    def test_deal_closes_at_the_last_offer(self):
        _, events = self.run_streaming(
            seller_replies=[reply("PROPOSAL", 300000), reply("PROPOSAL", 265000), reply("ACCEPT")],
            buyer_replies=[reply("PROPOSAL", 230000), reply("PROPOSAL", 250000)],
        )
        offers = [(e["player"], e["price"]) for e in events if e["type"] == "message" and e["action"] == "PROPOSAL"]
        self.assertEqual(
            offers, [("Seller", 300000), ("Buyer", 230000), ("Seller", 265000), ("Buyer", 250000)]
        )
        end = events[-1]
        self.assertEqual((end["type"], end["result"], end["final_price"], end["turn"]), ("end", "ACCEPT", 250000, 5))

    def test_only_the_message_reaches_the_other_agent(self):
        self.run_streaming(
            seller_replies=[reply("PROPOSAL", 300000, message="30만원에 팝니다")],
            buyer_replies=[reply("ACCEPT")],
        )
        self.assertEqual(self.buyer.conversation[-2], {"role": "user", "content": "30만원에 팝니다"})
        self.assertNotIn("속마음", self.buyer.conversation[-2]["content"])

    def test_rejected_reply_is_rewritten_and_never_recorded(self):
        over_budget = reply("PROPOSAL", 310000, message="예산 초과 제안")
        _, events = self.run_streaming(
            seller_replies=[reply("PROPOSAL", 320000), reply("ACCEPT")],
            buyer_replies=[over_budget, reply("PROPOSAL", 280000, message="28만원 어떠세요")],
        )
        self.assertEqual([e["type"] for e in events if e["turn"] == 2], ["loading", "retry", "message"])
        # the seller only ever sees the reply that passed
        self.assertEqual(self.seller.conversation[-2]["content"], "28만원 어떠세요")
        # the buyer keeps its valid reply; the rejected one and the warning are gone
        self.assertEqual(self.buyer.conversation[-1]["role"], "assistant")
        self.assertIn("280000", self.buyer.conversation[-1]["content"])
        self.assertFalse(any("System Warning" in m["content"] for m in self.buyer.conversation))
        self.assertFalse(any("310000" in m["content"] for m in self.buyer.conversation))
        self.assertEqual(events[-1]["final_price"], 280000)

    def test_three_rejected_replies_in_a_row_call_off_the_negotiation(self):
        too_low = reply("PROPOSAL", 200000)
        game, events = self.run_streaming(seller_replies=[too_low, too_low, too_low], buyer_replies=[])
        self.assertEqual([e["type"] for e in events], ["start", "loading", "retry", "retry", "retry", "error"])
        self.assertEqual(game.game_state[-1]["current_iteration"], "ABORTED")

    def test_reject_ends_the_negotiation(self):
        _, events = self.run_streaming(
            seller_replies=[reply("PROPOSAL", 320000)],
            buyer_replies=[reply("REJECT")],
        )
        self.assertEqual((events[-1]["type"], events[-1]["result"]), ("end", "REJECT"))

    def test_turn_limit_ends_in_timeout(self):
        _, events = self.run_streaming(
            seller_replies=[reply("PROPOSAL", 320000), reply("PROPOSAL", 310000)],
            buyer_replies=[reply("PROPOSAL", 230000), reply("PROPOSAL", 240000)],
            iterations=4,
        )
        self.assertEqual(events[-1]["result"], "TIMEOUT")

    def test_blocking_runner_settles_the_outcome(self):
        game, verifier = self.make_game(
            seller_replies=[reply("PROPOSAL", 300000), reply("ACCEPT")],
            buyer_replies=[reply("PROPOSAL", 270000)],
        )
        with contextlib.redirect_stdout(io.StringIO()):
            final = run_game_with_verifier(game, verifier)
        self.assertEqual(final["final_price"], 270000)
        summary = game.game_state[-1]["summary"]
        self.assertEqual(summary["final_response"], "ACCEPT")
        # seller profit = price - minimum, buyer profit = budget - price
        self.assertEqual(summary["player_outcome"], [270000 - SELLER_MIN, BUYER_MAX - 270000])
        with open(os.path.join(game.log_path, "game_state.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["class"], "BuySellGame")


if __name__ == "__main__":
    unittest.main()
