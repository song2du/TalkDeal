"""Plotly charts for the demo.

Both charts take ``offers``: the price proposals in the order they were made,
each ``{"round": int, "role": "Seller" | "Buyer", "price": int}``.
"""
import plotly.graph_objects as go

SELLER_COLOR = "#FF4B4B"
BUYER_COLOR = "#1E90FF"
ZOPA_FILL = "#EBF5EB"


def _add_zopa_band(fig, x_max, seller_min, buyer_max):
    """Shade the zone of possible agreement: seller's minimum up to buyer's budget."""
    fig.add_shape(
        type="rect",
        x0=0.5, y0=seller_min, x1=x_max + 0.5, y1=buyer_max,
        fillcolor=ZOPA_FILL,
        opacity=0.5,
        layer="below",
        line_width=0,
    )


def live_chart(offers, seller_min, buyer_max):
    """Offers so far, grouped by round trip. Redrawn after every turn."""
    # 같은 라운드 안에서 판매자는 왼쪽, 구매자는 오른쪽에 찍어 라벨이 겹치지 않게 함
    points = [(o["round"] + (-0.3 if o["role"] == "Seller" else 0.3), o["price"], o["role"]) for o in offers]
    rounds = sorted({o["round"] for o in offers})
    max_round = max(rounds)

    fig = go.Figure()
    _add_zopa_band(fig, max(x for x, _, _ in points), seller_min, buyer_max)
    for limit in (seller_min, buyer_max):
        fig.add_hline(y=limit, line_width=1, line_dash="dash", line_color="green", opacity=0.5)
    # 한도 값은 범례에 표시 (선 옆에 붙이면 축 눈금이나 제안가와 겹침)
    fig.add_trace(go.Scatter(
        x=[None],
        y=[None],
        mode="lines",
        line=dict(color="green", width=1, dash="dash"),
        name=f"ZOPA {seller_min:,} ~ {buyer_max:,}원",
    ))

    fig.add_trace(go.Scatter(
        x=[x for x, _, _ in points],
        y=[y for _, y, _ in points],
        mode="lines",
        line=dict(color="#A9A9A9", width=2, dash="dot"),
        name="협상 흐름",
        showlegend=False,
    ))
    for role, label, icon, color, text_position in [
        ("Seller", "판매자", "🦁", SELLER_COLOR, "top center"),
        ("Buyer", "구매자", "🐰", BUYER_COLOR, "bottom center"),
    ]:
        prices = [y for _, y, r in points if r == role]
        if not prices:
            continue
        fig.add_trace(go.Scatter(
            x=[x for x, _, r in points if r == role],
            y=prices,
            mode="markers+text",
            marker=dict(size=12, color=color, symbol="circle"),
            text=[f"{p:,}" for p in prices],
            textposition=text_position,
            textfont=dict(size=9),
            name=f"{icon} {label}",
            hovertemplate=label + ": %{y:,}원<extra></extra>",
        ))

    fig.update_layout(
        xaxis_title="협상 라운드 (왕복)",
        yaxis_title="가격 (원)",
        xaxis=dict(
            tickmode="array",
            tickvals=rounds,
            ticktext=[f"R{r}" for r in rounds],
            range=[0.5, max_round + 0.5],
            showgrid=False,
        ),
        yaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=40, b=20),
        height=350,
    )
    return fig


def summary_chart(offers, seller_min, seller_start, buyer_max, buyer_start):
    """Every offer in order, against the ZOPA and both sides' opening prices."""
    steps = list(range(1, len(offers) + 1))
    x_max = len(offers) or 1

    fig = go.Figure()
    _add_zopa_band(fig, x_max, seller_min, buyer_max)

    # 양측 시작가 (기준선)
    fig.add_trace(go.Scatter(
        x=steps,
        y=[seller_start] * len(steps),
        mode="markers",
        marker=dict(symbol="circle", size=8, color="#FFB6C1"),
        name="판매자 시작가",
        hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=steps,
        y=[buyer_start] * len(steps),
        mode="markers",
        marker=dict(symbol="circle", size=8, color="#87CEEB"),
        name="구매자 시작가",
        hoverinfo="skip",
    ))

    # 제안가 궤적
    fig.add_trace(go.Scatter(
        x=steps,
        y=[o["price"] for o in offers],
        mode="lines+markers+text",
        name="제안 가격",
        text=[f"{o['price']:,}" for o in offers],
        textposition="top center",
        line=dict(color="#A9A9A9", width=2),
        marker=dict(
            size=12,
            color=[SELLER_COLOR if o["role"] == "Seller" else BUYER_COLOR for o in offers],
            symbol="circle",
        ),
    ))

    fig.add_hline(y=seller_min, line_width=1, line_dash="dash", line_color="green", opacity=0.3, annotation_text="ZOPA Min")
    fig.add_hline(y=buyer_max, line_width=1, line_dash="dash", line_color="green", opacity=0.3, annotation_text="ZOPA Max")

    fig.update_layout(
        title=dict(text="<b>협상 제안 가격 변화 (Change of negotiation offer price)</b>", x=0.5),
        xaxis_title="Episode num",
        yaxis_title="Price (KRW)",
        xaxis=dict(tickmode="array", tickvals=steps, range=[0.5, x_max + 0.5], showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=80, b=20),
    )
    return fig
