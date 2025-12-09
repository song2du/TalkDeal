import sys

# 855라인까지 읽고, 그 이후에 깨끗한 코드만 추가
with open('app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# 855라인까지만 유지 (헬퍼 함수들까지)
clean_content = ''.join(lines[:856])

# 새로운 메인 레이아웃 추가
new_main_section = '''
# --- 4. 메인 레이아웃 ---
st.title("🟡 톡딜 (TalkDeal)")
st.markdown("##### AI 에이전트 실시간 협상 데모")

st.markdown("---")
st.subheader("🚀 협상 조건 설정")

# Import streaming function
try:
    from logic.negotiation import start_negotiation_streaming
    streaming_available = True
except ImportError as e:
    streaming_available = False
    st.error(f"스트리밍 모듈 로드 실패: {e}")

if streaming_available:
    with st.form("negotiation_form"):
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**📦 물품 정보**")
            item_name = st.text_input("물품명", value=scenarios.get("item_name", "아이폰 12 Mini"))
            
            st.markdown("**🦁 판매자 조건**")
            seller_start = st.number_input("판매 희망가 (원)", value=scenarios.get("seller_start", 300000), step=10000)
            seller_min = st.number_input("판매 최저가 (원)", value=scenarios.get("seller_min", 250000), step=10000)
        
        with col2:
            st.markdown("**💰 ZOPA 설정**")
            st.info(f"ZOPA = 판매 최저가 ~ 구매 최대가")
            
            st.markdown("**🐰 구매자 조건**")
            buyer_start = st.number_input("구매 희망가 (원)", value=scenarios.get("buyer_start", 200000), step=10000)
            buyer_max = st.number_input("구매 최대 예산 (원)", value=scenarios.get("buyer_max", 300000), step=10000)
        
        # ZOPA 유효성 검사
        if seller_min > buyer_max:
            st.warning("⚠️ 판매 최저가가 구매 최대가보다 높습니다. ZOPA가 존재하지 않아 협상이 불가능합니다!")
        else:
            st.success(f"✅ ZOPA 범위: {seller_min:,}원 ~ {buyer_max:,}원 (크기: {buyer_max - seller_min:,}원)")
        
        submitted = st.form_submit_button("🎯 협상 시작!", use_container_width=True)
    
    # 실시간 협상 실행
    if submitted:
        if seller_min > buyer_max:
            st.error("ZOPA가 존재하지 않아 협상을 시작할 수 없습니다.")
        else:
            st.markdown("---")
            st.markdown("### 💬 실시간 협상 진행")
            
            # 채팅 컨테이너
            chat_container = st.empty()
            status_container = st.empty()
            result_container = st.empty()
            
            messages = []
            final_result = None
            
            # 시작 메시지
            status_container.info("🔄 협상을 시작합니다... Kanana AI가 생각 중입니다.")
            
            try:
                # Generator로 실시간 스트리밍
                for turn_result in start_negotiation_streaming(
                    item_name=item_name,
                    seller_min=seller_min,
                    seller_start=seller_start,
                    buyer_max=buyer_max,
                    buyer_start=buyer_start
                ):
                    result_type = turn_result.get("type", "")
                    
                    if result_type == "start":
                        messages.append({
                            "role": "System",
                            "msg": turn_result.get("message", "협상 시작")
                        })
                    
                    elif result_type == "loading":
                        status_container.info(f"🔄 Turn {turn_result.get('turn', '')}: {turn_result.get('message', '생각 중...')}")
                    
                    elif result_type == "retry":
                        messages.append({
                            "role": "Referee",
                            "msg": turn_result.get("message", "")
                        })
                    
                    elif result_type == "message":
                        player = turn_result.get("player", "System")
                        message = turn_result.get("message", "")
                        price = turn_result.get("price")
                        action = turn_result.get("action", "")
                        
                        # 메시지 포맷팅
                        if price:
                            display_msg = f"{message}\\n💰 제안가: {price:,}원"
                        else:
                            display_msg = message
                        
                        if action == "ACCEPT":
                            display_msg += " ✅"
                        elif action == "REJECT":
                            display_msg += " ❌"
                        
                        messages.append({
                            "role": player,
                            "msg": display_msg
                        })
                        
                        status_container.success(f"✅ Turn {turn_result.get('turn', '')} 완료")
                    
                    elif result_type == "error":
                        messages.append({
                            "role": "System",
                            "msg": turn_result.get("message", "오류 발생")
                        })
                        final_result = "error"
                    
                    elif result_type == "end":
                        final_result = turn_result.get("result", "")
                        final_price = turn_result.get("final_price")
                        messages.append({
                            "role": "System",
                            "msg": turn_result.get("message", "협상 종료")
                        })
                        
                        if final_result == "ACCEPT" and final_price:
                            result_container.success(f"🎉 **협상 성공!** 최종 합의가: **{final_price:,}원**")
                        elif final_result == "REJECT":
                            result_container.error("❌ 협상이 결렬되었습니다.")
                        else:
                            result_container.warning("⏰ 협상 시간이 초과되었습니다.")
                    
                    # 채팅 UI 업데이트
                    html_parts = ['<div class="chat-container">']
                    for msg in messages:
                        safe_msg = str(msg.get('msg', '')).replace("<", "&lt;").replace(">", "&gt;")
                        safe_msg = safe_msg.replace("\\n", "<br>")
                        role = msg.get('role', 'System')
                        html_parts.append(make_chat_html(role, safe_msg))
                    html_parts.append('</div>')
                    
                    chat_container.markdown("".join(html_parts), unsafe_allow_html=True)
                
                status_container.empty()
                
            except Exception as e:
                st.error(f"❌ 협상 중 오류 발생: {e}")
                import traceback
                st.code(traceback.format_exc())
'''

# 파일 저장
with open('app.py', 'w', encoding='utf-8') as f:
    f.write(clean_content)
    f.write(new_main_section)

print("✅ app.py 파일이 깨끗하게 재작성되었습니다!")
