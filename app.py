"""Streamlit demo: two Kanana agents negotiate a second-hand deal, shown turn by turn.

Run with:  streamlit run app.py
"""
import traceback
from pathlib import Path

import streamlit as st

from logic.negotiation import start_negotiation_streaming
from ui.charts import live_chart
from ui.chat import render_chat
from ui.report import render_report

DEFAULTS = {
    "item_name": "아이폰 12 Mini",
    "seller_start": 320000,
    "seller_min": 250000,
    "buyer_start": 230000,
    "buyer_max": 300000,
}
PRICE_INPUT = dict(min_value=1000, max_value=100000000, step=10000)

st.set_page_config(layout="wide", page_title="톡딜(TalkDeal) - 협상 에이전트")

css = (Path(__file__).parent / "ui" / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>\n{css}</style>", unsafe_allow_html=True)


def validation_errors(seller_start, seller_min, buyer_start, buyer_max):
    errors = []
    if seller_start <= seller_min:
        errors.append("🦁 판매자의 최초 제시가는 마지노선보다 **높게** 설정해야 합니다.")
    if buyer_start >= buyer_max:
        errors.append("🐰 구매자의 최초 제시가는 최대 예산보다 **낮게** 설정해야 합니다.")
    if seller_min > buyer_max:
        errors.append("❌ ZOPA가 존재하지 않습니다. (판매자 마지노선 > 구매자 최대 예산)")
    return errors


def run_negotiation(item_name, seller_start, seller_min, buyer_start, buyer_max):
    st.markdown("---")
    st.markdown("### 💬 실시간 협상 진행")

    chat_col, graph_col = st.columns([1, 1])
    with chat_col:
        chat_container = st.empty()
    with graph_col:
        st.markdown("##### 📈 협상 가격 변화")
        graph_container = st.empty()
    status_container = st.empty()
    result_container = st.empty()

    messages = []  # 채팅창에 그릴 말풍선
    offers = []  # 가격 제안 기록: {"round", "role", "price"}
    current_round = 0
    final_result, final_price, end_turn = None, None, 0

    # 그래프를 다시 그릴 때마다 고유한 key가 필요함
    if "graph_update_counter" not in st.session_state:
        st.session_state.graph_update_counter = 0

    status_container.info("🔄 협상을 시작합니다... Kanana AI가 생각 중입니다.")

    try:
        for event in start_negotiation_streaming(
            item_name=item_name,
            seller_min=seller_min,
            seller_start=seller_start,
            buyer_max=buyer_max,
            buyer_start=buyer_start,
        ):
            kind = event.get("type", "")

            if kind == "start":
                messages.append({"role": "System", "msg": event.get("message", "협상 시작")})

            elif kind == "loading":
                status_container.info(f"🔄 Turn {event.get('turn', '')}: {event.get('message', '생각 중...')}")

            elif kind == "retry":
                # 검증기가 반려한 답변은 상대에게 전달되지 않고, 반려 사실만 표시됨
                messages.append({"role": "Referee", "msg": event.get("message", "")})

            elif kind == "message":
                player = event.get("player", "System")
                action = event.get("action", "")
                price = event.get("price")
                display_msg = event.get("message", "")

                if price and action not in ("ACCEPT", "REJECT"):
                    # 왕복 기준: 판매자가 제안할 때마다 새 라운드 시작
                    if player == "Seller":
                        current_round += 1
                    offers.append({"round": max(current_round, 1), "role": player, "price": price})
                    display_msg += f"\n💰 제안가: {price:,}원"

                if action == "ACCEPT":
                    display_msg += " ✅"
                elif action == "REJECT":
                    display_msg += " ❌"

                bubble = {"role": player, "msg": display_msg}
                if event.get("reason"):
                    bubble["thought"] = event["reason"]
                messages.append(bubble)

                status_container.success(f"✅ Turn {event.get('turn', '')} 완료")

            elif kind == "error":
                messages.append({"role": "System", "msg": event.get("message", "오류 발생")})
                final_result = "error"
                result_container.error(event.get("message", "오류 발생"))

            elif kind == "end":
                final_result = event.get("result", "")
                final_price = event.get("final_price")
                end_turn = event.get("turn", 0)
                messages.append({"role": "System", "msg": event.get("message", "협상 종료")})

                if final_result == "ACCEPT" and final_price:
                    result_container.success(f"🎉 **협상 성공!** 최종 합의가: **{final_price:,}원**")
                elif final_result == "REJECT":
                    result_container.error("❌ 협상이 결렬되었습니다.")
                else:
                    result_container.warning("⏰ 협상 시간이 초과되었습니다.")

            chat_container.markdown(render_chat(messages), unsafe_allow_html=True)

            if offers:
                st.session_state.graph_update_counter += 1
                graph_container.plotly_chart(
                    live_chart(offers, seller_min, buyer_max),
                    use_container_width=True,
                    key=f"rt_graph_{st.session_state.graph_update_counter}",
                )

        status_container.empty()

        if final_result == "ACCEPT":
            try:
                render_report(
                    offers,
                    final_price,
                    rounds=(end_turn + 1) // 2,
                    seller_min=seller_min,
                    seller_start=seller_start,
                    buyer_max=buyer_max,
                    buyer_start=buyer_start,
                )
            except Exception as e:
                st.error(f"그래프 생성 오류: {e}")

    except ValueError as e:
        if "SYSTEM_BLOCK" not in str(e):
            raise
        # 파서가 거래 형식을 해석하지 못한 경우: 세션을 중단함
        st.error("[SYSTEM ALERT] 비정상적인 출력 형식이 감지되었습니다.")
        st.warning(f"시스템 보호를 위해 협상 세션을 강제 종료합니다.\n\n로그: {e}")
        st.stop()

    except Exception as e:
        st.error(f"❌ 협상 중 오류 발생: {e}")
        st.code(traceback.format_exc())


st.title("🟡 톡딜 (TalkDeal)")
st.markdown("##### AI 에이전트 실시간 협상 데모")

st.markdown("---")
st.subheader("🚀 협상 조건 설정")

with st.form("negotiation_form_main"):
    st.markdown("**📦 물품 정보**")
    item_name = st.text_input("물품명", value=DEFAULTS["item_name"])

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**🦁 판매자 조건**")
        seller_start = st.number_input(
            "최초 제시가 (원)",
            value=DEFAULTS["seller_start"],
            help="마지노선보다 높게 설정해야 합니다",
            **PRICE_INPUT,
        )
        seller_min = st.number_input(
            "마지노선 (원)",
            value=DEFAULTS["seller_min"],
            help="이 가격 이하로는 판매하지 않습니다",
            **PRICE_INPUT,
        )
    with col2:
        st.markdown("**🐰 구매자 조건**")
        buyer_start = st.number_input(
            "최초 제시가 (원)",
            value=DEFAULTS["buyer_start"],
            key="buyer_start_input",
            help="최대 예산보다 낮게 설정해야 합니다",
            **PRICE_INPUT,
        )
        buyer_max = st.number_input(
            "최대 예산 (원)",
            value=DEFAULTS["buyer_max"],
            help="이 가격 이상으로는 구매하지 않습니다",
            **PRICE_INPUT,
        )

    submitted = st.form_submit_button("🎯 협상 시작!", use_container_width=True)

if submitted:
    errors = validation_errors(seller_start, seller_min, buyer_start, buyer_max)
    for error in errors:
        st.error(error)
    if not errors:
        run_negotiation(item_name, seller_start, seller_min, buyer_start, buyer_max)
