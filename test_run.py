from logic.negotiation import start_negotiation

if __name__ == "__main__":
    print("=== 톡딜 테스트 ===")
    item = input("물품명: ") or "아이폰 12 미니"
    s_min = input("판매자 마지노선: ") or "250000"
    s_start = input("판매자 희망가: ") or "320000"
    b_max = input("구매자 예산: ") or "300000"
    b_start = input("구매자 희망가: ") or "230000"
    
    # 함수 호출
    start_negotiation(item, s_min, s_start, b_max, b_start)