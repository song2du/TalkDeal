"""Run one negotiation in the terminal:  python run_cli.py

Press Enter at a prompt to keep the default (the iPhone 12 mini scenario from the experiment).
"""
from logic.negotiation import start_negotiation

if __name__ == "__main__":
    print("=== 톡딜 (TalkDeal) ===")
    item = input("물품명 [아이폰 12 미니]: ") or "아이폰 12 미니"
    seller_min = input("판매자 마지노선 [250000]: ") or "250000"
    seller_start = input("판매자 희망가 [320000]: ") or "320000"
    buyer_max = input("구매자 예산 [300000]: ") or "300000"
    buyer_start = input("구매자 희망가 [230000]: ") or "230000"

    start_negotiation(item, seller_min, seller_start, buyer_max, buyer_start)
