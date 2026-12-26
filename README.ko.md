<div align="center">

# 톡딜 (TalkDeal)

**중고거래 협상 에이전트**

두 LLM 에이전트가 구매자와 판매자를 대신해 가격을 협상하고,<br/>
룰 베이스 검증기가 어느 쪽도 사용자의 가격 한도를 넘지 못하게 막는다.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Kanana 2](https://img.shields.io/badge/LLM-Kanana%202-FEE500)
![Award](https://img.shields.io/badge/%EC%B9%B4%EC%B9%B4%EC%98%A4%20%C3%97%20KSC%202025-%EC%9E%A5%EB%A0%A4%EC%83%81-3c1e1e)

[프로젝트 페이지](https://song2du.github.io/projects/secondhand-negotiation-agent/ko/) · [English](README.md)

<img src="docs/images/demo.png" alt="톡딜 데모: 두 에이전트의 대화와 추론, 그 옆의 실시간 제안가 그래프" width="820"/>

<sub>실험 노트북에 저장된 Kanana 2 실행 기록을 데모 화면에서 재생한 모습. 중고 아이폰 12 미니, 판매자 마지노선 25만 원, 구매자 최대 예산 30만 원.</sub>

</div>

## 배경

국내 중고거래 시장은 계속 커지고 있고, 그만큼 분쟁도 늘고 있다. 갈등의 상당 부분은 협상 단계에서 시작된다. 양쪽 모두 자신이 실제로 받아들일 수 있는 가격을 숨기고, 서로를 믿지 못하기 때문이다.

톡딜은 에이전트가 사용자를 대신해 협상하게 한다. 판매자는 마지노선을, 구매자는 최대 예산을 입력한다. 두 값이 겹치는 구간(ZOPA, 협상 가능 영역)이 있다면 에이전트는 그 안에서 빠르게 합의에 도달해야 하고, 사용자는 흥정에 시간과 감정을 쓰지 않아도 된다.

AI 에이전트 경진대회 (카카오 × KSC 2025) 상위 10팀 본선 진출, 장려상. 2025년 11월부터 12월까지 진행했다.

## 전체 아키텍처

LLM 에이전트 간 협상을 위한 오픈소스 프레임워크 [NegotiationArena](https://github.com/vinid/NegotiationArena)를 기반으로 했다. 이 저장소는 그 위에 한국어 프롬프트, 카카오 Kanana 2 에이전트, 룰 베이스 검증기, 반려된 답을 다시 쓰게 하는 턴 루프를 추가했다.

```mermaid
flowchart TD
    S["판매자: 최초 제시가와 마지노선 입력"] --> A
    B["구매자: 최초 제시가와 최대 예산 입력"] --> A
    A["차례가 된 에이전트 (Kanana 2)가<br/>태그 형식으로 답을 작성"] --> V{"검증기<br/>모델이 아닌 평범한 코드"}
    V -- "규칙 위반: 사유와 함께 반려" --> A
    V -- "세 번 연속 실패" --> X["협상 중단"]
    V -- "통과" --> P["파서가 답을 분리"]
    P -- "메시지" --> O["상대 에이전트의 턴"]
    P -- "추론" --> UI["화면에만 표시"]
    P -- "ACCEPT" --> D["마지막 제안가로 거래 성사"]
    O --> A
```

### 검증기

프롬프트로 모델에게 가격 한도를 지키라고 지시할 수는 있지만, 지킨다고 보장할 수는 없다. 그래서 한도를 모델에게 맡기지 않았다. 모든 답은 상대에게 전달되기 전에 [`logic/engine/verifier.py`](logic/engine/verifier.py)를 거친다.

| 검사 | 규칙 |
| --- | --- |
| 형식 | 답에 결정(제안, 수락, 거절)이 적혀 있고, 제안이라면 가격이 있어야 한다. |
| 가격 한도 | 판매자는 마지노선 아래로 제안하거나 수락할 수 없다. 구매자는 최대 예산 위로 제안하거나 수락할 수 없다. |
| 제안의 합리성 | 새 제안은 이미 테이블에 올라온 제안보다 자신에게 불리할 수 없다. |

규칙을 어긴 답은 상대 에이전트에게 전달되지 않고, 사유와 함께 작성한 에이전트에게 돌려보낸다.

```text
[System Warning]: 직전 답변이 규정 위반으로 반려되었습니다.
사유: 경고: 당신의 최소 판매가는 250000원입니다. 240000원에 제안하면 손해입니다! 가격을 올리세요.
```

다시 쓴 답이 통과하면 경고는 에이전트의 대화 기록에서 지우고 통과한 답만 남긴다. 세 번 연속 어기면 협상을 중단한다.

### 에이전트가 보는 것

에이전트는 태그 형식으로 답하고, 파서가 이를 공개 정보와 비공개 정보로 나눈다. 아래는 저장된 실행 기록에서 판매자 에이전트의 세 번째 턴이다.

```xml
<reason> 구매자 제안(230,000원)은 판매 최소가(250,000원) 미만이므로 거절합니다.
         구매자와 판매 희망가의 중간값인 265,000원을 새로운 제안으로 제시합니다. </reason>
<player answer> PROPOSAL </player answer>
<newly proposed trade> Player RED Gives 중고 아이폰 12 미니: 1| Player BLUE Gives 원: 265000 </newly proposed trade>
<message> 제안 감사합니다. 230,000원은 판매 최소가보다 낮아 거래가 어렵습니다. 265,000원은 어떠신가요? </message>
```

| 태그 | 누가 보는가 |
| --- | --- |
| `message` | 상대 에이전트. 답 가운데 상대에게 전달되는 유일한 부분이다. |
| `player answer`, `newly proposed trade` | 검증기와 게임. 제안, 수락, 거절 여부와 가격을 담는다. |
| `reason` | 화면에만 표시된다. 에이전트가 왜 그렇게 행동했는지 사용자에게 보여준다. |

사용자의 한도는 자기 에이전트의 프롬프트에만 들어간다. 판매자의 마지노선은 구매자 측에, 구매자의 최대 예산은 판매자 측에 전달되지 않는다.

## 실험 및 평가

중고 아이폰 12 미니 한 건을 대상으로 했다. 판매자 마지노선은 25만 원, 구매자 최대 예산은 30만 원이다. 사람은 최대 10분, 에이전트는 최대 10턴까지 협상했고 총 15쌍을 비교했다.

| | 사람 | GPT-4o 에이전트 | Kanana 2 에이전트 |
| --- | :---: | :---: | :---: |
| 협상 성사율 | 60% | 100% | 100% |
| 평균 턴 수 | 9.2 | 2.8 | 2.3 |
| 합의 가격의 표준편차 | 7,857원 | 9,869원 | 6,223원 |

두 에이전트 모두 모든 협상을 성사시켰고, 에이전트의 합의 가격은 전부 판매자 마지노선과 구매자 최대 예산 사이에 들어왔다. Kanana 2 에이전트는 사람의 4분의 1 정도 턴으로 합의했다.

에이전트 실행 기록은 [`notebooks/TalkDeal_experiment.ipynb`](notebooks/TalkDeal_experiment.ipynb)에 출력과 함께 남아 있다. 자세한 내용은 [프로젝트 페이지](https://song2du.github.io/projects/secondhand-negotiation-agent/ko/)에 정리했다.

<div align="center">
<img src="docs/images/report.png" alt="협상 후 리포트: ZOPA 위에 그린 모든 제안가와 최종 합의가, 협상 라운드 수" width="760"/>

<sub>거래가 성사되면 데모는 모든 제안가를 ZOPA 위에 그리고, 양측이 이익을 어떻게 나눴는지 보여준다.</sub>
</div>

## 실행 방법

Python 3.10과, Kanana 2를 서빙하는 OpenAI 호환 엔드포인트가 필요하다.

```bash
git clone https://github.com/song2du/TalkDeal.git
cd TalkDeal
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # KANANA_API와 KANANA_BASE_URL을 채운다
```

| 명령 | 설명 |
| --- | --- |
| `streamlit run app.py` | 웹 데모. 양측 조건을 입력하고 협상을 턴 단위로 지켜본다. |
| `python run_cli.py` | 같은 협상을 터미널에서 실행한다. |
| `python -m unittest discover -s tests -t .` | 검증기와 턴 루프 테스트. 정해진 답을 내는 에이전트를 쓰므로 API 키가 필요 없다. |

`OPENAI_API_KEY`는 노트북의 GPT-4o 비교 실험을 다시 돌릴 때만 필요하다.

## 저장소 구조

```text
TalkDeal/
├── app.py                      Streamlit 데모
├── run_cli.py                  터미널 실행 스크립트
├── logic/
│   ├── negotiation.py          양측 조건으로 협상을 구성하는 진입점
│   ├── engine/
│   │   ├── verifier.py         룰 베이스 검증기
│   │   └── game_loop.py        턴 루프: 검증, 반려, 재시도, 중단
│   ├── games/buy_sell_game/    한국어 시스템 프롬프트와 답 파서
│   └── negotiationarena/       NegotiationArena 프레임워크와 agents/kanana.py
├── ui/                         데모의 채팅창, 그래프, 리포트
├── notebooks/                  출력이 저장된 실험 노트북
├── tests/                      단위 테스트
└── docs/                       대회 제안서와 README 이미지
```

`docs/TalkDeal_proposal_ko.pdf`는 대회 초기에 제출한 제안서다. 이후 아키텍처가 바뀌었으므로, 최종 프로토타입은 이 README와 코드를 기준으로 보면 된다.

## 한계점

- 실제로 쓸 수 있는 서비스가 아니라 프로토타입이다. 협상 전체를 전지적 시점에서 보여주며, 양측이 각자의 기기에서 조건을 입력하고 채팅 서비스 안에서 에이전트가 대화하는 흐름은 구현하지 못했다.
- 실험 규모가 작다. 물품 1개, 15쌍, 임의로 정한 가격이다. 협상 성사율, 턴 수, 가격 분포를 측정했을 뿐 에이전트가 만든 합의에 사용자가 만족하는지는 확인하지 못했다.
- 검증기는 한도를 지키게 할 뿐 협상을 잘하게 만들지는 않는다. 저장된 GPT-4o 실행 15회 중 9회가 판매자 마지노선인 25만 원에 합의했다.
- 검증기는 제안 가격과 형식만 확인하고 문장은 보지 않는다. 에이전트가 메시지 속에서 한도에 대한 정보를 흘릴 수 있다. 위 예시에서도 판매자는 23만 원이 자신의 최소가보다 낮다고 구매자에게 말한다.

## 팀과 감사의 말

카카오와 한국정보과학회가 주최한 AI 에이전트 경진대회에 팀 깍쟁이들(3명)로 참가해 만들었다. [송이두](https://song2du.github.io/)가 팀장으로 프로젝트를 총괄하고 `logic/`의 협상 로직을 구현했다. 팀원 두 명은 웹 데모와 사람 대상 실험을 맡았다.

`logic/negotiationarena/`의 협상 프레임워크는 [NegotiationArena](https://github.com/vinid/NegotiationArena)에서 가져왔다.

```bibtex
@article{bianchi2024llms,
  title   = {How Well Can LLMs Negotiate? NegotiationArena Platform and Analysis},
  author  = {Federico Bianchi and Patrick John Chia and Mert Yuksekgonul and Jacopo Tagliabue and Dan Jurafsky and James Zou},
  year    = {2024},
  eprint  = {2402.05863},
  journal = {arXiv},
}
```
