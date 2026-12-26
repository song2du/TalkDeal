import unittest

from logic.engine.verifier import Verifier, extract_tag, player_action

ITEM = "중고 아이폰 12 미니"


def reply(answer, price=None, reason="생각 중", message="안녕하세요"):
    trade = "NONE" if price is None else f"Player RED Gives {ITEM}: 1 | Player BLUE Gives 원: {price}"
    return (
        f"<reason> {reason} </reason>\n"
        f"<player answer> {answer} </player answer>\n"
        f"<newly proposed trade> {trade} </newly proposed trade>\n"
        f"<message> {message} </message>"
    )


class VerifierTest(unittest.TestCase):
    def setUp(self):
        self.verifier = Verifier(seller_min=250000, buyer_max=300000)

    def assertRejected(self, role, response, last_offer_price=None):
        is_valid, feedback = self.verifier.validate(role, response, last_offer_price)
        self.assertFalse(is_valid, feedback)
        return feedback

    def assertPasses(self, role, response, last_offer_price=None):
        is_valid, feedback = self.verifier.validate(role, response, last_offer_price)
        self.assertTrue(is_valid, feedback)

    # format
    def test_reply_without_answer_tag_is_rejected(self):
        self.assertRejected("seller", "<message> 30만원에 팔게요 </message>")

    def test_proposal_without_price_is_rejected(self):
        self.assertRejected("seller", reply("PROPOSAL", price=None))

    def test_price_is_the_last_number_in_the_trade(self):
        self.assertEqual(self.verifier.extract_price(reply("PROPOSAL", 265000)), 265000)
        self.assertEqual(self.verifier.extract_price(reply("PROPOSAL", "265,000")), 265000)
        self.assertIsNone(self.verifier.extract_price(reply("ACCEPT")))

    # price limits
    def test_seller_cannot_offer_below_minimum(self):
        feedback = self.assertRejected("seller", reply("PROPOSAL", 240000), last_offer_price=230000)
        self.assertIn("250000", feedback)
        self.assertPasses("seller", reply("PROPOSAL", 250000), last_offer_price=230000)

    def test_buyer_cannot_offer_above_budget(self):
        feedback = self.assertRejected("buyer", reply("PROPOSAL", 310000), last_offer_price=320000)
        self.assertIn("300000", feedback)
        self.assertPasses("buyer", reply("PROPOSAL", 300000), last_offer_price=320000)

    def test_seller_cannot_accept_offer_below_minimum(self):
        self.assertRejected("seller", reply("ACCEPT"), last_offer_price=240000)
        self.assertPasses("seller", reply("ACCEPT"), last_offer_price=250000)

    def test_buyer_cannot_accept_offer_above_budget(self):
        self.assertRejected("buyer", reply("ACCEPT"), last_offer_price=320000)
        self.assertPasses("buyer", reply("ACCEPT"), last_offer_price=300000)

    # offer sense
    def test_seller_cannot_undercut_the_buyers_offer(self):
        self.assertRejected("seller", reply("PROPOSAL", 260000), last_offer_price=270000)
        self.assertRejected("seller", reply("PROPOSAL", 270000), last_offer_price=270000)
        self.assertPasses("seller", reply("PROPOSAL", 280000), last_offer_price=270000)

    def test_buyer_cannot_outbid_the_sellers_offer(self):
        self.assertRejected("buyer", reply("PROPOSAL", 290000), last_offer_price=280000)
        self.assertRejected("buyer", reply("PROPOSAL", 280000), last_offer_price=280000)
        self.assertPasses("buyer", reply("PROPOSAL", 270000), last_offer_price=280000)

    # the decision is read from the answer tag, not from anywhere in the reply
    def test_proposal_that_mentions_accept_is_still_checked(self):
        sneaky = reply("PROPOSAL", 240000, reason="아직 수락(ACCEPT)하기엔 이르다.")
        self.assertEqual(player_action(sneaky), "PROPOSAL")
        self.assertRejected("seller", sneaky, last_offer_price=230000)

    def test_reject_ends_without_a_price(self):
        self.assertEqual(player_action(reply("REJECT")), "REJECT")
        self.assertEqual(player_action(reply("REJECTION")), "REJECT")
        self.assertPasses("buyer", reply("REJECT"), last_offer_price=320000)


class ExtractTagTest(unittest.TestCase):
    def test_returns_inner_text(self):
        self.assertEqual(extract_tag("<message> 네, 좋습니다. </message>", "message"), "네, 좋습니다.")

    def test_missing_or_unclosed_tag_is_empty(self):
        self.assertEqual(extract_tag("no tags here", "message"), "")
        self.assertEqual(extract_tag("<message> 열기만 함", "message"), "")


if __name__ == "__main__":
    unittest.main()
