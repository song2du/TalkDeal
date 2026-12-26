"""Post-negotiation report: where the deal landed inside the ZOPA and who conceded how much."""
import streamlit as st

from ui.charts import summary_chart


def render_report(offers, final_price, rounds, seller_min, seller_start, buyer_max, buyer_start):
    st.markdown("---")
    st.subheader("📈 ZOPA 협상 과정 분석")
    st.plotly_chart(
        summary_chart(offers, seller_min, seller_start, buyer_max, buyer_start),
        use_container_width=True,
    )

    zopa_size = buyer_max - seller_min
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("ZOPA 범위", f"{seller_min:,}원 ~ {buyer_max:,}원")
    col2.metric("ZOPA 크기", f"{zopa_size:,}원")
    col3.metric("최종 합의가", f"{final_price:,}원" if final_price else "미합의")
    col4.metric("협상 라운드", f"{rounds}회")

    with st.expander("📊 협상 결과 상세 분석", expanded=True):
        if not final_price:
            st.warning("합의된 최종 가격이 없어 분석할 수 없습니다.")
            return

        # 1. 이익 공유: ZOPA 안에서 생긴 이익을 양측이 어떻게 나눴는가
        if zopa_size > 0:
            seller_surplus = final_price - seller_min
            buyer_surplus = buyer_max - final_price
            seller_share = seller_surplus / zopa_size * 100
            buyer_share = buyer_surplus / zopa_size * 100

            st.subheader("💰 이익 공유 (Surplus Share)")
            st.write(f"ZOPA(협상 가능 범위) 내에서 발생한 총 이익 **{zopa_size:,}원**을 어떻게 나누었는지 보여줍니다.")
            st.progress(min(max(seller_share / 100, 0.0), 1.0))
            s_col, b_col = st.columns(2)
            with s_col:
                st.write(f"🦁 **판매자 이익**: {seller_share:.1f}% (+{seller_surplus:,}원)")
                st.caption(f"(최소 판매가 {seller_min:,}원 대비)")
            with b_col:
                st.write(f"🐰 **구매자 이익**: {buyer_share:.1f}% (+{buyer_surplus:,}원)")
                st.caption(f"(최대 예산 {buyer_max:,}원 대비)")

        st.divider()

        # 2. 양보 분석: 각자 시작가에서 얼마나 물러났는가
        st.subheader("🤝 양보 분석")
        c_col1, c_col2 = st.columns(2)
        with c_col1:
            seller_concession = seller_start - final_price
            seller_room = seller_start - seller_min
            seller_rate = seller_concession / seller_room * 100 if seller_room else 0
            st.metric("판매자 총 양보", f"-{seller_concession:,}원", f"{seller_rate:.1f}% 양보")
            st.caption(f"희망가 {seller_start:,}원 → 최종 {final_price:,}원")
        with c_col2:
            buyer_concession = final_price - buyer_start
            buyer_room = buyer_max - buyer_start
            buyer_rate = buyer_concession / buyer_room * 100 if buyer_room else 0
            st.metric("구매자 총 양보", f"+{buyer_concession:,}원", f"{buyer_rate:.1f}% 양보")
            st.caption(f"희망가 {buyer_start:,}원 → 최종 {final_price:,}원")

        if seller_min <= final_price <= buyer_max:
            st.success(f"✅ 합의 성공! 최종 가격({final_price:,}원)이 ZOPA 범위 내에 있습니다.")
        else:
            st.warning(f"⚠️ 합의 가격({final_price:,}원)이 ZOPA 범위를 벗어났습니다.")
