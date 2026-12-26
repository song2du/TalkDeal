"""Turn loop that puts the verifier between the two agents.

Each turn the current agent writes a reply, the verifier checks it, and a reply
that breaks a rule is sent back with the reason. Only a reply that passes is
recorded and shown to the other agent. After ``max_retries`` rejected replies in
a row the negotiation is called off.
"""
from logic.engine.verifier import PROPOSAL, extract_tag, player_action
from logic.negotiationarena.constants import (
    ACCEPTING_TAG,
    AGENT_ONE,
    MESSAGE_TAG,
    PROPOSED_TRADE_TAG,
    REASONING_TAG,
    REJECTION_TAG,
)

WARNING_TEMPLATE = (
    "[System Warning]: 직전 답변이 규정 위반으로 반려되었습니다.\n"
    "사유: {feedback}\n"
    "해당 규칙을 준수하여 다시 제안하세요."
)


def run_game_with_verifier_streaming(game, verifier, max_retries=3):
    """Run the negotiation, yielding one event dict per step so a UI can render it live.

    Event types: ``start``, ``loading`` (an agent is thinking), ``retry`` (a reply
    was sent back), ``message`` (a reply passed), ``error`` (called off after too
    many rejected replies) and ``end`` (result is ACCEPT, REJECT or TIMEOUT).
    """
    game.game_state[0]["current_iteration"] = "START"
    game.log_state()

    yield {"type": "start", "turn": 0, "message": "협상이 시작되었습니다! 🎯"}

    for turn in range(1, game.iterations + 1):
        game.game_state.append({"current_iteration": turn, "turn": "None"})

        # 판매자(Player RED)가 먼저 시작하고 번갈아 진행
        player = game.players[(turn - 1) % 2]
        role = "seller" if player.agent_name == AGENT_ONE else "buyer"
        label = "Seller" if role == "seller" else "Buyer"

        yield {
            "type": "loading",
            "turn": turn,
            "role": role,
            "player": label,
            "message": f"{'판매자' if role == 'seller' else '구매자'}가 생각 중...",
        }

        # 상대방의 직전 턴에서 넘어오는 것은 <message> 내용뿐
        last_offer_price = None
        if turn > 1:
            previous = game.game_state[-2]
            last_offer_price = verifier.extract_price(previous["player_public_answer_string"])
            player.update_conversation_tracking("user", previous["player_public_info_dict"][MESSAGE_TAG])

        # 검증을 통과할 때까지 다시 쓰게 함
        response, candidate, feedback = None, None, None
        warnings_sent = 0
        for attempt in range(1, max_retries + 1):
            candidate = player.chat()
            is_valid, feedback = verifier.validate(role, candidate, last_offer_price)
            if is_valid:
                response = candidate
                break

            yield {
                "type": "retry",
                "turn": turn,
                "role": role,
                "player": label,
                "message": f"⚠️ 검증 실패 ({attempt}/{max_retries}): {feedback}",
            }
            player.update_conversation_tracking("user", WARNING_TEMPLATE.format(feedback=feedback))
            warnings_sent += 1

        if response is None:
            game.game_state.append(
                {
                    "current_iteration": "ABORTED",
                    "turn": "Error",
                    "reason": feedback,
                    "last_invalid_response": candidate,
                }
            )
            game.log_state()
            yield {
                "type": "error",
                "turn": turn,
                "message": f"❌ 협상 실패: {player.agent_name} 에이전트가 {max_retries}회 연속 검증에 실패했습니다.",
            }
            return

        # 통과한 답변만 대화 기록에 남기고, 반려 경고는 지움
        for _ in range(warnings_sent):
            player.conversation.pop()
        player.update_conversation_tracking("assistant", response)

        parsed = game.game_interface.parse(response)
        state = game.game_state[-1]
        state["turn"] = role
        state["player_public_info_dict"] = parsed.public
        state["player_private_info_dict"] = parsed.secret
        state["player_public_answer_string"] = response
        game.log_state()

        action = player_action(response)
        price = verifier.extract_price(response)

        yield {
            "type": "message",
            "turn": turn,
            "role": role,
            "player": label,
            "message": extract_tag(response, MESSAGE_TAG) or parsed.public.get(MESSAGE_TAG, ""),
            "proposal": extract_tag(response, PROPOSED_TRADE_TAG),
            "reason": extract_tag(response, REASONING_TAG),
            "action": action,
            "price": price,
            "raw_response": response,
        }

        if action == ACCEPTING_TAG:
            # 수락은 테이블에 올라와 있던 마지막 제안가로 거래를 성사시킴
            yield {
                "type": "end",
                "turn": turn,
                "result": ACCEPTING_TAG,
                "message": "🎉 협상 성공! 거래가 성사되었습니다.",
                "final_price": last_offer_price if last_offer_price is not None else price,
            }
            return

        if action == REJECTION_TAG:
            yield {
                "type": "end",
                "turn": turn,
                "result": REJECTION_TAG,
                "message": "❌ 협상 결렬: 거래가 성사되지 않았습니다.",
            }
            return

    yield {
        "type": "end",
        "turn": game.iterations,
        "result": "TIMEOUT",
        "message": "⏰ 협상 시간 초과: 최대 턴에 도달했습니다.",
    }


def run_game_with_verifier(game, verifier, max_retries=3):
    """Blocking version for the terminal and the experiment notebook.

    Prints each step, settles the game once it ends (so ``game.game_state[-1]``
    carries the outcome summary) and returns the final event.
    """
    final_event = None
    for event in run_game_with_verifier_streaming(game, verifier, max_retries):
        kind = event["type"]
        if kind == "loading":
            print(f"\n--- [Turn {event['turn']}: {event['player']}] ---")
        elif kind == "message":
            print(event["raw_response"])
        else:
            print(event["message"])

        if kind in ("end", "error"):
            final_event = event

    if final_event and final_event.get("result") in (ACCEPTING_TAG, REJECTION_TAG):
        game.after_game_ends()
        game.log_state()

    return final_event
