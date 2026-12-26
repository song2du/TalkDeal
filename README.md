<div align="center">

# TalkDeal (톡딜)

**A second-hand trading negotiation agent, built to resolve the information asymmetry between buyer and seller**

🏆 **Top 10 Finalist, Honorable Mention** · Kakao x KIISE AI Agent Competition (2025)

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Kanana 2](https://img.shields.io/badge/LLM-Kanana%202-FEE500)

[Project page](https://song2du.github.io/projects/secondhand-negotiation-agent/) · [한국어](README.ko.md)

<img src="docs/images/demo.png" alt="TalkDeal demo: the two agents' chat with their private reasoning, next to a live chart of the offers" width="820"/>

<sub>The demo replaying a Kanana 2 run recorded in the experiment notebook: used iPhone 12 mini, seller minimum ₩250,000, buyer budget ₩300,000.</sub>

</div>

## How it works

The project is built on [NegotiationArena](https://github.com/vinid/NegotiationArena), an open-source framework for negotiation between LLM agents. On top of it this repository adds Korean prompts, an agent for Kakao's Kanana 2, a rule-based checker, and a turn loop that makes an agent rewrite a reply the checker sent back.

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.svg">
  <img src="docs/images/architecture.svg" alt="Architecture: the controller sits between the user interface and the buyer and seller agents. A reply goes through the verifier and the XML parser into the session state, which feeds the next turn. A rejected reply goes back to the controller." width="860">
</picture>
</div>

| Component | What it does | Code |
| --- | --- | --- |
| Controller | Runs the turns: asks the agent whose turn it is for a reply and passes on what the other side may see. | [`logic/engine/game_loop.py`](logic/engine/game_loop.py) |
| Buyer and seller agents | Kanana 2. Each is prompted with its own user's limit and never the other side's. A reply is written in four tags: `<reason>`, `<player answer>`, `<newly proposed trade>`, `<message>`. | [`logic/negotiationarena/agents/kanana.py`](logic/negotiationarena/agents/kanana.py) |
| Verifier | Checks every reply with fixed rules before the other side sees it: the format is right, the price is within the user's limit (the seller's minimum, the buyer's budget), and a new offer is not worse for the agent than the one already on the table. A reply that breaks a rule goes back with the reason to be rewritten (red dashed line), and three in a row call the negotiation off. | [`logic/engine/verifier.py`](logic/engine/verifier.py) |
| Parser | Splits a reply that passed into its tags. Only `<message>` is passed to the other agent, and `<reason>` is shown only on screen. | [`logic/games/buy_sell_game/game.py`](logic/games/buy_sell_game/game.py) |
| Session state | Keeps each turn's result. The controller reads it for the next turn, and an accept closes the deal at the last offered price. | `game.game_state` |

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
└── docs/images/                README images
```

## Team and acknowledgements

Built by team 깍쟁이들 for the AI Agent Competition hosted by Kakao and the Korean Institute of Information Scientists and Engineers (KIISE).

| Member | Role |
| --- | --- |
| [Yidu Song](https://song2du.github.io/) (송이두) | Project lead and service planning<br/>Negotiation engine customization and prompt optimization<br/>Design and implementation of the checker |
| Insung An (안인성) | UI design and implementation<br/>Real-time system integration |
| Sejin Han (한세진) | Running the human experiment<br/>Data analysis and visualization<br/>Demo video |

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
