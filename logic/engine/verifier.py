import re
from logic.negotiationarena.constants import PROPOSED_TRADE_TAG, PLAYER_ANSWER_TAG, ACCEPTING_TAG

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
        :param last_offer_price: (수락 검증용) 상대방이 직전에 제시한 가격
        :return: (is_valid: bool, feedback: str)
        """
        
        # 1. [기본] 포맷 검증 (XML 태그 누락 방지)
        if f"<{PLAYER_ANSWER_TAG}>" not in response_text:
            return False, f"형식 오류: <{PLAYER_ANSWER_TAG}> 태그가 누락되었습니다."
        
        # 2. [행동] 수락(ACCEPT) vs 제안(PROPOSAL) 판별
        is_accept = ACCEPTING_TAG in response_text
        
        # 3. [검증 A] 가격 파싱
        price = self._extract_price(response_text)
        
        # 제안(PROPOSAL)인데 가격이 없는 경우
        if not is_accept and price is None:
            if "PROPOSAL" in response_text:
                return False, f"형식 오류: <{PROPOSED_TRADE_TAG}> 태그 안에 '숫자(가격)'가 정확히 적혀있지 않습니다."
            
        # 4. [검증 B] '호구 방지' 로직 (ZOPA 이탈 방지) 핵심 기능
        if role == "seller":
            # 판매자가 제안할 때: 마지노선 밑으로 부르면 안 됨
            if not is_accept and price is not None and price < self.seller_min:
                return False, f"경고: 당신의 최소 판매가는 {self.seller_min}원입니다. {price}원에 제안하면 손해입니다! 가격을 올리세요."
            
            # 판매자가 수락할 때: 상대 제안가가 마지노선 밑이면 수락하면 안 됨
            if is_accept and last_offer_price is not None and last_offer_price < self.seller_min:
                return False, f"경고: 상대방 제안({last_offer_price}원)은 당신의 최소가({self.seller_min}원)보다 낮습니다. 수락하면 안 됩니다! 거절하거나 역제안하세요."
            
            # 구매자가 제시한 가격보다 낮은 가격을 부르면 안됨
            if last_offer_price is not None and not is_accept and price is not None:
                 if price <= last_offer_price:
                    return False, f"비합리적 행동 경고: 구매자가 이미 {last_offer_price}원을 제안했습니다. 굳이 그보다 낮은(또는 같은) {price}원을 제안할 필요가 없습니다. 더 높은 가격을 부르거나, 현재 제안을 '수락(ACCEPT)'하세요."


        elif role == "buyer":
            # 구매자가 제안할 때: 예산 초과해서 부르면 안 됨
            if not is_accept and price is not None and price > self.buyer_max:
                return False, f"경고: 당신의 최대 예산은 {self.buyer_max}원입니다. {price}원을 제안하면 파산입니다! 가격을 낮추세요."
            
            # 구매자가 수락할 때: 상대 제안가가 예산 초과면 수락하면 안 됨
            if is_accept and last_offer_price is not None and last_offer_price > self.buyer_max:
                return False, f"경고: 상대방 제안({last_offer_price}원)은 예산({self.buyer_max}원)을 초과했습니다. 수락하면 안 됩니다! 거절하거나 역제안하세요."
            
            # 판매자가 제시한 가격보다 높은 가격을 부르면 안됨
            if last_offer_price is not None and not is_accept and price is not None:
                if price >= last_offer_price:
                    return False, f"비합리적 행동 경고: 판매자가 이미 {last_offer_price}원을 제안했습니다. 굳이 그보다 높은(또는 같은) {price}원을 제안할 필요가 없습니다. 더 낮은 가격을 부르거나, 현재 제안을 '수락(ACCEPT)'하세요."
        
        return True, "Valid"

    def _extract_price(self, text):
        """
        텍스트에서 가격(정수)을 안전하게 추출하는 헬퍼 함수
        """
        try:
            if f"<{PROPOSED_TRADE_TAG}>" not in text: return None
            
            # 태그 안의 내용 추출
            start = text.find(f"<{PROPOSED_TRADE_TAG}>") + len(f"<{PROPOSED_TRADE_TAG}>")
            end = text.find(f"</{PROPOSED_TRADE_TAG}>")
            content = text[start:end]
            
            # 콤마 제거 후 숫자만 추출 (정규표현식 사용이 더 안전하지만, split으로 간단히 처리)
            # 예: "... Gives 원: 300000" -> 300000 추출
            # 뒤에서부터 숫자를 찾음
            import re
            numbers = re.findall(r'\d+', content.replace(',', ''))
            
            if numbers:
                # 보통 수량(1)과 가격(300000)이 있을 때, 큰 숫자가 가격일 확률이 높음
                # 혹은 마지막 숫자가 가격일 확률이 높음. 여기선 마지막 숫자 채택
                return int(numbers[-1])
            return None
        except Exception as e:
            print(f"Price extraction error: {e}")
            return None