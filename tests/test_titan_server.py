import json
import threading
import unittest
import urllib.error
import urllib.request

import torch

from titan_core.config import ModelConfig
from titan_core.model import TitanLanguageModel
from titan_core.server import create_server


class TitanServerTests(unittest.TestCase):
    def setUp(self):
        config = ModelConfig(block_size=96, n_layer=1, n_head=1, n_embd=16, dropout=0.0)
        model = TitanLanguageModel(config).eval()
        self.server = create_server(model, torch.device("cpu"), port=0, bearer_token="test-token")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, path, payload=None, token=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(self.base + path, data=data, headers=headers)
        return urllib.request.urlopen(req, timeout=5)

    def test_health_endpoint(self):
        with self.request("/health") as response:
            body = json.loads(response.read())
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["engine"], "TITAN")
        self.assertTrue(body["ready_for_inference"])
        self.assertFalse(body["quality_validated"])

    def test_chat_requires_bearer_token(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.request("/v1/chat", {"message": "hello"})
        self.assertEqual(caught.exception.code, 401)

    def test_chat_endpoint_returns_conversation_id(self):
        with self.request("/v1/chat", {"message": "hello"}, "test-token") as response:
            body = json.loads(response.read())
        self.assertEqual(body["engine"], "TITAN")
        self.assertTrue(body["conversation_id"])
        self.assertIsInstance(body["answer"], str)

    def test_chat_endpoint_accepts_evidence_context(self):
        with self.request("/v1/chat", {"message": "Where is Paris?", "evidence": "Paris is in France."}, "test-token") as response:
            body = json.loads(response.read())
        self.assertEqual(body["engine"], "TITAN")
        self.assertIsInstance(body["answer"], str)

    def test_non_loopback_requires_token(self):
        config = ModelConfig(block_size=8, n_layer=1, n_head=1, n_embd=8)
        model = TitanLanguageModel(config)
        with self.assertRaises(ValueError):
            create_server(model, torch.device("cpu"), host="0.0.0.0", port=0)


if __name__ == "__main__":
    unittest.main()
