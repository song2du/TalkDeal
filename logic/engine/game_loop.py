import time
from logic.negotiationarena.constants import AGENT_ONE, AGENT_TWO

def run_game_with_verifier(game, verifier, max_retries=3):
    
    # 게임 초기화 
    game.game_state[0]["current_iteration"] = "START"
    game.log_state()
    
    # 턴 반복 
    for i in range(1, game.iterations + 1):
        game.game_state.append({"current_iteration": i, "turn": "None"})
        
        # 현재 턴의 플레이어 결정
        turn_idx = (i - 1) % 2
        current_player = game.players[turn_idx]
        role = "seller" if current_player.agent_name == AGENT_ONE else "buyer"
        
        # 상대방 메시지 파싱
        last_message = ""
        if i > 1:
            last_message = game.game_state[-2]["player_public_info_dict"]["message"]
            last_response_full = game.game_state[-2]["player_public_answer_string"]
            last_offer_price = verifier._extract_price(last_response_full)
        else:
            last_offer_price = None

        if i > 1:
            current_player.update_conversation_tracking("user", last_message)
        
        print(f"\n--- [Turn {i}: {current_player.agent_name} ({role})] ---")

        retry_count = 0
        valid_response = None
        
        while retry_count < max_retries: 

            # 생각하기
            response = current_player.chat()
            # 검증
            is_valid, feedback = verifier.validate(role, response, last_offer_price)
            
            if is_valid:
                print(f"검증 통과!")
                current_player.update_conversation_tracking("assistant", response)

                if retry_count > 0:
                    for _ in range(retry_count):
                        if current_player.conversation:
                            current_player.conversation.pop()
                    print(f"[System] 경고 메시지 {retry_count}개 삭제 완료.")
                valid_response = response
                break
                    
            else:
                retry_count += 1
                print(f"[검증기 경고: {retry_count}/{max_retries}] {feedback}")

                warning_msg = f"[System Warning]: 직전 답변이 규정 위반으로 반려되었습니다.\n사유: {feedback}\n해당 규칙을 준수하여 다시 제안하세요."
                current_player.update_conversation_tracking("user", warning_msg)

        # 최대 재시도 횟수 초과 시, 마지막 응답을 그냥 사용하거나 강제 종료
        if valid_response is None:
            error_msg = f"[SYSTEM ERROR] {current_player.agent_name} 에이전트가 {max_retries}회 연속 검증에 실패했습니다. 협상을 강제 종료합니다."
            print(error_msg)
            
            # 실패 로그 저장 (나중에 디버깅용)
            game.game_state.append({
                "current_iteration": "ABORTED",
                "turn": "Error",
                "reason": feedback,
                "last_invalid_response": response # 마지막으로 뱉은 이상한 말 저장
            })
            game.log_state()
            return # 함수 즉시 종료 (협상 파기)

        # 3. 게임 상태 업데이트 (Game Engine에 등록)
        # 이미 chat()을 하면서 conversation은 업데이트 되었으니, Game State만 맞추면 됨
        # BuySellGame의 내부 로직을 위해 step() 결과물을 흉내내서 저장
        
        parsed_response = game.game_interface.parse(valid_response)

        # 1. 공개 정보 (메시지, 제안 등) 저장
        game.game_state[-1]["player_public_info_dict"] = parsed_response.public 

        # 2. [핵심] 비공개 정보 (Reasoning, 목표 등) 저장 -> 이거 없으면 KeyError!
        game.game_state[-1]["player_private_info_dict"] = parsed_response.secret 

        # 3. 원본 응답 문자열 저장
        game.game_state[-1]["player_public_answer_string"] = valid_response

        print(f"\n[Agent Output]") 
        # 원본 run() 함수에 있던 view_state 메서드를 호출합니다.
        game.view_state(
            ignore=[
                # 너무 길어서 가리고 싶은 필드가 있다면 여기에 추가
                "player_public_info_dict", 
                "player_private_info_dict",
                "player_state",
            ]
        )
        
        # 로그 파일 저장
        game.log_state()

        # 4. 종료 조건 확인 (ACCEPT / REJECT)
        if "ACCEPT" in valid_response or "REJECT" in valid_response:
            print("\n게임 종료 조건 달성!")
            game.after_game_ends() # 결과 정산 (이익 계산 등)
            game.log_state()
            break
            
    print("협상 종료")


def run_game_with_verifier_streaming(game, verifier, max_retries=3):
    """
    실시간 스트리밍을 위한 Generator 버전
    각 턴마다 결과를 yield하여 UI에서 실시간 표시 가능
    """
    from logic.negotiationarena.constants import MESSAGE_TAG, PROPOSED_TRADE_TAG, PLAYER_ANSWER_TAG, ACCEPTING_TAG, REASONING_TAG
    
    def get_tag_contents(response, tag):
        """XML 태그 내용 추출"""
        start = response.find(f"<{tag}>")
        end = response.find(f"</{tag}>")
        if start == -1 or end == -1:
            return ""
        return response[start + len(f"<{tag}>"):end].strip()
    
    # 게임 초기화 
    game.game_state[0]["current_iteration"] = "START"
    game.log_state()
    
    yield {
        "type": "start",
        "turn": 0,
        "message": "협상이 시작되었습니다! 🎯"
    }
    
    # 턴 반복 
    last_offer_price = None
    for i in range(1, game.iterations + 1):
        game.game_state.append({"current_iteration": i, "turn": "None"})
        
        # 현재 턴의 플레이어 결정
        turn_idx = (i - 1) % 2
        current_player = game.players[turn_idx]
        role = "seller" if current_player.agent_name == AGENT_ONE else "buyer"
        
        # 로딩 상태 yield
        yield {
            "type": "loading",
            "turn": i,
            "role": role,
            "player": "Seller" if role == "seller" else "Buyer",
            "message": f"{'판매자' if role == 'seller' else '구매자'}가 생각 중..."
        }
        
        # 상대방 메시지 파싱
        last_message = ""
        if i > 1:
            last_message = game.game_state[-2]["player_public_info_dict"]["message"]
            last_response_full = game.game_state[-2]["player_public_answer_string"]
            last_offer_price = verifier._extract_price(last_response_full)
        else:
            last_offer_price = None

        if i > 1:
            current_player.update_conversation_tracking("user", last_message)

        retry_count = 0
        valid_response = None
        
        while retry_count < max_retries: 
            # LLM 호출
            response = current_player.chat()
            # 검증
            is_valid, feedback = verifier.validate(role, response, last_offer_price)
            
            if is_valid:
                current_player.update_conversation_tracking("assistant", response)

                if retry_count > 0:
                    for _ in range(retry_count):
                        if current_player.conversation:
                            current_player.conversation.pop()
                valid_response = response
                break
                    
            else:
                retry_count += 1
                # 검증 실패 알림
                yield {
                    "type": "retry",
                    "turn": i,
                    "role": role,
                    "player": "Seller" if role == "seller" else "Buyer",
                    "message": f"⚠️ 검증 실패 ({retry_count}/{max_retries}): {feedback}"
                }
                
                warning_msg = f"[System Warning]: 직전 답변이 규정 위반으로 반려되었습니다.\n사유: {feedback}\n해당 규칙을 준수하여 다시 제안하세요."
                current_player.update_conversation_tracking("user", warning_msg)

        # 최대 재시도 횟수 초과 시 강제 종료
        if valid_response is None:
            game.game_state.append({
                "current_iteration": "ABORTED",
                "turn": "Error",
                "reason": feedback,
                "last_invalid_response": response
            })
            game.log_state()
            
            yield {
                "type": "error",
                "turn": i,
                "message": f"❌ 협상 실패: {current_player.agent_name} 에이전트가 검증에 실패했습니다."
            }
            return

        # --- 응답 처리 및 상태 업데이트 (성공 시) ---
        parsed_response = game.game_interface.parse(valid_response)
        # 중요: 다음 턴에서 참조할 수 있도록 game_state에 저장
        game.game_state[-1]["player_public_info_dict"] = parsed_response.public 
        game.game_state[-1]["player_public_answer_string"] = valid_response
        game.game_state[-1]["turn"] = role
        game.log_state()
        
        # 응답 파싱
        message = get_tag_contents(valid_response, MESSAGE_TAG) or parsed_response.public.get("message", "")
        proposal = get_tag_contents(valid_response, PROPOSED_TRADE_TAG)
        player_answer = get_tag_contents(valid_response, PLAYER_ANSWER_TAG)
        reason = get_tag_contents(valid_response, REASONING_TAG)
        
        # 가격 추출
        price = verifier._extract_price(valid_response)
        
        # 턴 결과 yield
        yield {
            "type": "message",
            "turn": i,
            "role": role,
            "player": "Seller" if role == "seller" else "Buyer",
            "message": message,
            "proposal": proposal,
            "reason": reason,
            "action": player_answer.strip().upper() if player_answer else "PROPOSAL",
            "price": price,
            "raw_response": valid_response
        }

        # ACCEPT 처리
        if player_answer and ACCEPTING_TAG in player_answer.upper():
            # 최종 가격 결정 (현재 제안가 없으면 이전 제안가 사용)
            final_price = price if price else last_offer_price
            
            yield {
                "type": "end",
                "turn": i,
                "result": "ACCEPT",
                "message": "🎉 협상 성공! 거래가 성사되었습니다.",
                "final_price": final_price
            }
            return
    # 최대 턴 도달
    yield {
        "type": "end",
        "turn": game.iterations,
        "result": "TIMEOUT",
        "message": "⏰ 협상 시간 초과: 최대 턴에 도달했습니다."
    }