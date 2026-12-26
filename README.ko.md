<div align="center">

# 톡딜 (TalkDeal)

**구매자와 판매자 사이의 정보 비대칭을 해결하기 위한 중고거래 협상 에이전트**

🏆 **상위 10팀 본선 진출, 장려상** · 카카오x한국정보과학회 AI 에이전트 경진대회 (2025)

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Kanana 2](https://img.shields.io/badge/LLM-Kanana%202-FEE500)

[프로젝트 페이지](https://song2du.github.io/projects/secondhand-negotiation-agent/ko/) · [English](README.md)

<img src="docs/images/demo.png" alt="톡딜 데모: 두 에이전트의 대화와 추론, 그 옆의 실시간 제안가 그래프" width="820"/>

<sub>실험 노트북에 저장된 Kanana 2 실행 기록을 데모 화면에서 재생한 모습. 중고 아이폰 12 미니, 판매자 마지노선 25만 원, 구매자 최대 예산 30만 원.</sub>

</div>

## 전체 아키텍처

LLM 에이전트 간 협상을 위한 오픈소스 프레임워크 [NegotiationArena](https://github.com/vinid/NegotiationArena)를 기반으로 했다. 이 저장소는 그 위에 한국어 프롬프트, 카카오 Kanana 2 에이전트, 룰 베이스 검증기, 반려된 답을 다시 쓰게 하는 턴 루프를 추가했다.

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.svg">
  <img src="docs/images/architecture.svg" alt="아키텍처: 컨트롤러가 사용자 인터페이스와 구매자, 판매자 에이전트 사이에 있다. 답은 검증기와 XML 파서를 거쳐 세션 상태에 저장되고 다음 턴으로 이어진다. 반려된 답은 컨트롤러로 돌아간다." width="860">
</picture>
</div>

| 구성 요소 | 역할 | 코드 |
| --- | --- | --- |
| Controller | 턴을 진행한다. 차례가 된 에이전트에게 답을 받고, 상대가 봐도 되는 부분만 전달한다. | [`logic/engine/game_loop.py`](logic/engine/game_loop.py) |
| Buyer / Seller Agent | Kanana 2. 각자 자기 사용자의 한도만 프롬프트로 받고, 상대의 한도는 받지 않는다. 답은 `<reason>`, `<player answer>`, `<newly proposed trade>`, `<message>` 태그 형식으로 쓴다. | [`logic/negotiationarena/agents/kanana.py`](logic/negotiationarena/agents/kanana.py) |
| Verifier | 모든 답을 상대에게 전달하기 전에 룰 베이스로 검사한다. 형식이 맞는지, 가격이 사용자의 한도(판매자 마지노선, 구매자 최대 예산) 안인지, 새 제안이 이미 올라온 제안보다 자신에게 불리하지 않은지 본다. 어긴 답은 사유와 함께 돌려보내 다시 쓰게 하고(빨간 점선), 세 번 연속 어기면 협상을 중단한다. | [`logic/engine/verifier.py`](logic/engine/verifier.py) |
| Parser | 통과한 답을 태그별로 분리한다. 상대 에이전트에게는 `<message>`만 전달되고, `<reason>`은 화면에만 표시된다. | [`logic/games/buy_sell_game/game.py`](logic/games/buy_sell_game/game.py) |
| Session State | 턴마다 결과를 저장한다. 컨트롤러가 다음 턴에 읽고, 수락하면 마지막 제안가로 거래가 성사된다. | `game.game_state` |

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
└── docs/images/                README 이미지
```

## 팀과 감사의 말

카카오x한국정보과학회 AI 에이전트 경진대회에 팀 깍쟁이들로 참가해 만들었다.

| 팀원 | 역할 |
| --- | --- |
| [송이두](https://song2du.github.io/) | 프로젝트 총괄 및 서비스 기획<br/>협상 엔진 커스터마이징 및 프롬프트 최적화<br/>검증 시스템 설계 및 구현 |
| 안인성 | UI 설계 및 구현<br/>실시간 시스템 연동 |
| 한세진 | 인간 기반 실험 운영<br/>데이터 분석 및 시각화<br/>데모 영상 제작 |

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
