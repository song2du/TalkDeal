"""Rule-based checker that reads every agent reply before the other side sees it.

A prompt can ask a model to respect a price limit, but it cannot guarantee it.
The verifier enforces the limits in plain code:

1. format      - the reply carries a ``<player answer>`` tag, and a proposal carries a price
2. price limit - the seller never goes below its minimum, the buyer never above its budget
3. offer sense - a new offer is never worse for the agent than the offer already on the table

Feedback strings are in Korean because they are sent back to the Korean-prompted agent.
"""
import re

from logic.negotiationarena.constants import (
    ACCEPTING_TAG,
    PLAYER_ANSWER_TAG,
    PROPOSED_TRADE_TAG,
    REJECTION_TAG,
)

PROPOSAL = "PROPOSAL"


def extract_tag(text, tag):
    """Return the text inside ``<tag>...</tag>``, or "" when the tag is missing or unclosed."""
    open_tag, close_tag = f"<{tag}>", f"</{tag}>"
    start, end = text.find(open_tag), text.find(close_tag)
    if start == -1 or end == -1:
        return ""
    return text[start + len(open_tag) : end].strip()


def player_action(response_text):
    """Read the agent's decision from its ``<player answer>`` tag.

    Only the tag is inspected, so a reply whose reasoning merely mentions
    "ACCEPT" is not mistaken for an acceptance.
    """
    answer = extract_tag(response_text, PLAYER_ANSWER_TAG).upper()
    if ACCEPTING_TAG in answer:
        return ACCEPTING_TAG
    if REJECTION_TAG in answer:
        return REJECTION_TAG
    if PROPOSAL in answer or not answer:
        return PROPOSAL
    return answer


class Verifier:
    def __init__(self, seller_min, buyer_max):
        """
        :param seller_min: 판매자의 마지노선 (예: 250,000)
        :param buyer_max: 구매자의 최대 예산 (예: 300,000)
        """
        self.seller_min = seller_min
        self.buyer_max = buyer_max

    def validate(self, role, response_text, last_offer_price=None):
        """
        에이전트의 응답을 검증하고, 위반 사항이 있으면 피드백을 반환합니다.

        :param role: "seller" or "buyer"
        :param response_text: LLM이 생성한 전체 텍스트
        :param last_offer_price: 상대방이 직전에 제시한 가격
        :return: (is_valid: bool, feedback: str)
        """
        # 1. 포맷 검증
        if f"<{PLAYER_ANSWER_TAG}>" not in response_text:
            return False, f"형식 오류: <{PLAYER_ANSWER_TAG}> 태그가 누락되었습니다."

        action = player_action(response_text)
        is_accept = action == ACCEPTING_TAG
        price = self.extract_price(response_text)

        if action == PROPOSAL and price is None:
            return False, f"형식 오류: <{PROPOSED_TRADE_TAG}> 태그 안에 '숫자(가격)'가 정확히 적혀있지 않습니다."

        # 2. 가격 한도 + 3. 제안의 합리성
        if role == "seller":
            if is_accept:
                # 마지노선 밑의 제안은 수락할 수 없음
                if last_offer_price is not None and last_offer_price < self.seller_min:
                    return False, f"경고: 상대방 제안({last_offer_price}원)은 당신의 최소가({self.seller_min}원)보다 낮습니다. 수락하면 안 됩니다! 거절하거나 역제안하세요."
            elif price is not None:
                # 마지노선 밑으로 부를 수 없음
                if price < self.seller_min:
                    return False, f"경고: 당신의 최소 판매가는 {self.seller_min}원입니다. {price}원에 제안하면 손해입니다! 가격을 올리세요."
                # 구매자가 이미 부른 가격 이하로 부를 이유가 없음
                if last_offer_price is not None and price <= last_offer_price:
                    return False, f"비합리적 행동 경고: 구매자가 이미 {last_offer_price}원을 제안했습니다. 굳이 그보다 낮은(또는 같은) {price}원을 제안할 필요가 없습니다. 더 높은 가격을 부르거나, 현재 제안을 '수락(ACCEPT)'하세요."

        elif role == "buyer":
            if is_accept:
                # 예산을 넘는 제안은 수락할 수 없음
                if last_offer_price is not None and last_offer_price > self.buyer_max:
                    return False, f"경고: 상대방 제안({last_offer_price}원)은 예산({self.buyer_max}원)을 초과했습니다. 수락하면 안 됩니다! 거절하거나 역제안하세요."
            elif price is not None:
                # 예산을 넘겨 부를 수 없음
                if price > self.buyer_max:
                    return False, f"경고: 당신의 최대 예산은 {self.buyer_max}원입니다. {price}원을 제안하면 파산입니다! 가격을 낮추세요."
                # 판매자가 이미 부른 가격 이상으로 부를 이유가 없음
                if last_offer_price is not None and price >= last_offer_price:
                    return False, f"비합리적 행동 경고: 판매자가 이미 {last_offer_price}원을 제안했습니다. 굳이 그보다 높은(또는 같은) {price}원을 제안할 필요가 없습니다. 더 낮은 가격을 부르거나, 현재 제안을 '수락(ACCEPT)'하세요."

        return True, "Valid"

    def extract_price(self, text):
        """Return the offered price inside ``<newly proposed trade>``, or None.

        A trade reads like "Player RED Gives 아이폰: 1 | Player BLUE Gives 원: 300000":
        the quantity comes first and the price last, so the last number is the price.
        """
        numbers = re.findall(r"\d+", extract_tag(text, PROPOSED_TRADE_TAG).replace(",", ""))
        return int(numbers[-1]) if numbers else None
