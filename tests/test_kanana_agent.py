import os
import unittest
from unittest import mock

import requests

from logic.negotiationarena.agents.kanana import KananaAgent
from logic.negotiationarena.constants import AGENT_ONE

ENV = {"KANANA_API": "secret-key", "KANANA_BASE_URL": "https://kanana.example/v1/"}


class KananaAgentTest(unittest.TestCase):
    def test_missing_configuration_is_reported(self):
        with mock.patch.dict(os.environ, {"KANANA_API": "", "KANANA_BASE_URL": ""}):
            with self.assertRaisesRegex(RuntimeError, "KANANA_BASE_URL"):
                KananaAgent(agent_name=AGENT_ONE)

    @mock.patch.dict(os.environ, ENV)
    def test_chat_posts_the_conversation_and_returns_the_reply(self):
        agent = KananaAgent(agent_name=AGENT_ONE)
        agent.init_agent("시스템 프롬프트", "역할")
        response = mock.Mock()
        response.json.return_value = {"choices": [{"message": {"content": "답변"}}]}
        with mock.patch("requests.post", return_value=response) as post:
            self.assertEqual(agent.chat(), "답변")

        url = post.call_args.args[0]
        self.assertEqual(url, "https://kanana.example/v1/chat/completions")
        self.assertEqual(post.call_args.kwargs["json"]["messages"], agent.conversation)
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer secret-key")

    @mock.patch.dict(os.environ, ENV)
    def test_api_failure_raises_instead_of_posing_as_a_reply(self):
        agent = KananaAgent(agent_name=AGENT_ONE)
        with mock.patch("requests.post", side_effect=requests.ConnectionError("down")):
            with self.assertRaisesRegex(RuntimeError, "Kanana API request failed"):
                agent.chat()

    @mock.patch.dict(os.environ, ENV)
    def test_logged_state_leaves_out_the_api_key(self):
        state = KananaAgent(agent_name=AGENT_ONE).get_state()
        self.assertNotIn("secret-key", str(state))
        self.assertEqual(state["class"], "KananaAgent")


if __name__ == "__main__":
    unittest.main()
