<div align="center">

# TalkDeal (톡딜)

**A negotiation agent for second-hand trading**

Two LLM agents negotiate a price on behalf of a buyer and a seller,<br/>
and a rule-based checker makes sure neither one ever breaks its user's price limit.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Kanana 2](https://img.shields.io/badge/LLM-Kanana%202-FEE500)
![Award](https://img.shields.io/badge/Kakao%20%C3%97%20KSC%202025-Top%2010%20Finalist-3c1e1e)

[Project page](https://song2du.github.io/projects/secondhand-negotiation-agent/) · [한국어](README.ko.md)

<img src="docs/images/demo.png" alt="TalkDeal demo: the two agents' chat with their private reasoning, next to a live chart of the offers" width="820"/>

<sub>The demo replaying a Kanana 2 run recorded in the experiment notebook: used iPhone 12 mini, seller minimum ₩250,000, buyer budget ₩300,000.</sub>

</div>

## Why

Second-hand trades in Korea keep growing, and so do the disputes. Much of the friction starts at the negotiation step, where each side hides what it would really accept and neither trusts the other.

TalkDeal lets an agent negotiate for each user. The seller gives a minimum price and the buyer gives a maximum budget. As long as the two overlap (the zone of possible agreement, or ZOPA), the agents should close a deal inside it quickly, without the users spending time or patience on haggling.

Top 10 Finalist and Honorable Mention at the AI Agent Competition (Kakao × KSC 2025). Built in November and December 2025.

## How it works

The project is built on [NegotiationArena](https://github.com/vinid/NegotiationArena), an open-source framework for negotiation between LLM agents. On top of it this repository adds Korean prompts, an agent for Kakao's Kanana 2, a rule-based checker, and a turn loop that makes an agent rewrite a reply the checker sent back.

```mermaid
flowchart TD
    S["Seller sets an asking price and a minimum"] --> A
    B["Buyer sets a first offer and a budget"] --> A
    A["The agent whose turn it is (Kanana 2)<br/>writes a tagged reply"] --> V{"Checker<br/>plain code, not a model"}
    V -- "breaks a rule: sent back with the reason" --> A
    V -- "3 failures in a row" --> X["Negotiation called off"]
    V -- "passes" --> P["Parser splits the reply"]
    P -- "message" --> O["Other agent takes its turn"]
    P -- "reasoning" --> UI["Shown on screen only"]
    P -- "ACCEPT" --> D["Deal at the last offered price"]
    O --> A
```

### The checker

A prompt can tell a model to respect a price limit, but it cannot guarantee that the model will. So the limits are not left to the model. Every reply goes through [`logic/engine/verifier.py`](logic/engine/verifier.py) before the other side sees it.

| Check | Rule |
| --- | --- |
| Format | The reply states its decision, and a proposal carries a price. |
| Price limit | The seller never offers or accepts below its minimum. The buyer never offers or accepts above its budget. |
| Offer sense | A new offer is never worse for the agent than the offer already on the table. |

A reply that breaks a rule never reaches the other agent. It goes back to its author with the reason:

```text
[System Warning]: 직전 답변이 규정 위반으로 반려되었습니다.
사유: 경고: 당신의 최소 판매가는 250000원입니다. 240000원에 제안하면 손해입니다! 가격을 올리세요.
```

> Your last reply broke a rule and was sent back. Reason: your minimum selling price is ₩250,000, so offering ₩240,000 is a loss. Raise the price.

Once a rewritten reply passes, the warning is removed from the agent's history and only the valid reply is kept. After three failures in a row the negotiation is called off.

### What each agent sees

An agent answers in tags. The parser splits them into a public part and a private part. This is the seller agent's third turn from the recorded run:

```xml
<reason> 구매자 제안(230,000원)은 판매 최소가(250,000원) 미만이므로 거절합니다.
         구매자와 판매 희망가의 중간값인 265,000원을 새로운 제안으로 제시합니다. </reason>
<player answer> PROPOSAL </player answer>
<newly proposed trade> Player RED Gives 중고 아이폰 12 미니: 1| Player BLUE Gives 원: 265000 </newly proposed trade>
<message> 제안 감사합니다. 230,000원은 판매 최소가보다 낮아 거래가 어렵습니다. 265,000원은 어떠신가요? </message>
```

| Tag | Who sees it |
| --- | --- |
| `message` | The other agent. It is the only part of the reply that is passed on. |
| `player answer`, `newly proposed trade` | The checker and the game: propose, accept or reject, and the price. |
| `reason` | Nobody but the screen. It shows the user why the agent acted as it did. |

A user's limit goes only into their own agent's prompt. The seller's minimum is never shown to the buyer side, and the buyer's budget is never shown to the seller side.

## Results

One trade was tested: a used iPhone 12 mini with a seller minimum of ₩250,000 and a buyer budget of ₩300,000. People negotiated for up to 10 minutes and agents for up to 10 turns, with 15 pairs in total.

| | People | GPT-4o agents | Kanana 2 agents |
| --- | :---: | :---: | :---: |
| Deals reached | 60% | 100% | 100% |
| Average number of turns | 9.2 | 2.8 | 2.3 |
| Spread of agreed prices (standard deviation) | ₩7,857 | ₩9,869 | ₩6,223 |

Both kinds of agents closed every negotiation, and every agent deal landed between the seller's minimum and the buyer's budget. Kanana 2 agents needed about a quarter of the turns people needed.

[`notebooks/TalkDeal_experiment.ipynb`](notebooks/TalkDeal_experiment.ipynb) keeps the saved output of the agent runs. The [project page](https://song2du.github.io/projects/secondhand-negotiation-agent/) has the full write-up.

<div align="center">
<img src="docs/images/report.png" alt="Post-negotiation report: every offer plotted against the ZOPA, with the agreed price and the number of rounds" width="760"/>

<sub>After a deal, the demo plots every offer against the ZOPA and reports how the two sides split it.</sub>
</div>

## Run it

You need Python 3.10 and an OpenAI-compatible endpoint that serves Kanana 2.

```bash
git clone https://github.com/song2du/TalkDeal.git
cd TalkDeal
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in KANANA_API and KANANA_BASE_URL
```

| Command | What it does |
| --- | --- |
| `streamlit run app.py` | Web demo: set both sides' conditions and watch the negotiation turn by turn. |
| `python run_cli.py` | The same negotiation in the terminal. |
| `python -m unittest discover -s tests -t .` | Tests for the checker and the turn loop. They use scripted agents, so no API key is needed. |

`OPENAI_API_KEY` is only needed to rerun the GPT-4o baseline in the notebook.

## Repository layout

```text
TalkDeal/
├── app.py                      Streamlit demo
├── run_cli.py                  Terminal runner
├── logic/
│   ├── negotiation.py          Builds a negotiation from the two users' conditions
│   ├── engine/
│   │   ├── verifier.py         Rule-based checker
│   │   └── game_loop.py        Turn loop: check, send back, retry, call off
│   ├── games/buy_sell_game/    Korean system prompt and reply parser
│   └── negotiationarena/       NegotiationArena framework, plus agents/kanana.py
├── ui/                         Chat window, charts and report for the demo
├── notebooks/                  Experiment notebook with saved outputs
├── tests/                      Unit tests
└── docs/                       Competition proposal (Korean) and README images
```

`docs/TalkDeal_proposal_ko.pdf` is the proposal submitted at the start of the competition. The architecture changed after it was written, so this README and the code describe the final prototype.

## Limitations

- This is a prototype that shows the whole negotiation from above. The real flow, where each user enters their own conditions on their own device and the agents talk inside a chat service, is not built.
- The experiment is small: one item, 15 pairs and made-up prices. It measured deal rate, turn count and price spread, not how satisfied a user would be with the deal their agent made.
- The checker keeps agents inside their limits. It does not make them negotiate well. In the 15 saved GPT-4o runs, 9 ended at ₩250,000, exactly the seller's minimum.
- The checker reads the offered price and the format, not the wording. An agent can still leak information about its limit in a message. In the example above, the seller tells the buyer that ₩230,000 is below its minimum.

## Team and acknowledgements

Built by team 깍쟁이들 (three members) for the AI Agent Competition hosted by Kakao and the Korean Institute of Information Scientists and Engineers. [Yidu Song](https://song2du.github.io/) led the team and wrote the negotiation logic in `logic/`. Two teammates built the web demo and ran the human experiment.

The negotiation framework in `logic/negotiationarena/` comes from [NegotiationArena](https://github.com/vinid/NegotiationArena):

```bibtex
@article{bianchi2024llms,
  title   = {How Well Can LLMs Negotiate? NegotiationArena Platform and Analysis},
  author  = {Federico Bianchi and Patrick John Chia and Mert Yuksekgonul and Jacopo Tagliabue and Dan Jurafsky and James Zou},
  year    = {2024},
  eprint  = {2402.05863},
  journal = {arXiv},
}
```
