"""KakaoTalk-style chat window, rendered as HTML (styled by ui/style.css)."""
import html


def _escape(text):
    return html.escape(str(text), quote=False).replace("\n", "<br>")


def _bubble(role, msg, thought=None):
    msg = _escape(msg)
    # 에이전트의 속마음(<reason>)은 화면에만 표시되고 상대 에이전트에게는 전달되지 않음
    thought_html = f'<div class="integrated-thought">💭 {_escape(thought)}</div>' if thought else ""

    if role == "Seller":
        return f'<div class="message-row seller-row"><div class="profile-img">🦁</div><div class="seller-content"><div class="seller-name">판매자</div>{thought_html}<div class="bubble-seller">{msg}</div></div></div>'
    if role == "Buyer":
        return f'<div class="message-row buyer-row"><div class="buyer-col">{thought_html}<div class="bubble-buyer">{msg}</div></div></div>'
    if role == "Referee":
        return f'<div class="message-row system-row"><div class="referee-bubble">{msg}</div></div>'
    return f'<div class="message-row system-row"><div class="system-bubble">{msg}</div></div>'


def render_chat(messages):
    """messages: [{"role": "Seller" | "Buyer" | "Referee" | "System", "msg": str, "thought": str (optional)}]"""
    bubbles = "".join(_bubble(m.get("role", "System"), m.get("msg", ""), m.get("thought")) for m in messages)
    return f'<div class="chat-container">{bubbles}</div>'
