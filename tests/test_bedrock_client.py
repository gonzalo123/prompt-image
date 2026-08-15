import base64
import json
from pathlib import Path
from typing import Any

import pytest

from src.ai.bedrock_client import BedrockClient
from src.settings import Settings


class FakeRuntime:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def invoke_model(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {"body": FakeBody(json.dumps({"images": [base64.b64encode(b"image").decode()]}))}

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {
            "output": {
                "message": {
                    "content": [
                        {
                            "text": '{"prompt":"A polished image", "summary":"Una imagen"}'
                        }
                    ]
                }
            }
        }


class FakeBody:
    def __init__(self, value: str) -> None:
        self.value = value

    def read(self) -> bytes:
        return self.value.encode()


def test_generate_image_writes_bedrock_image(monkeypatch: Any, tmp_path: Path) -> None:
    runtime = FakeRuntime()
    monkeypatch.setattr("src.ai.bedrock_client.boto3.Session", lambda **_: FakeSession(runtime))
    client = BedrockClient(Settings())

    result = client.generate_image("A lighthouse", tmp_path / "image.jpg", "16:9", "jpeg")

    assert result.read_bytes() == b"image"
    assert json.loads(runtime.calls[0]["body"].decode("utf-8"))["prompt"] == "A lighthouse"


def test_generate_image_explains_stability_finish_reason(monkeypatch: Any, tmp_path: Path) -> None:
    runtime = RejectedRuntime()
    monkeypatch.setattr("src.ai.bedrock_client.boto3.Session", lambda **_: FakeSession(runtime))
    client = BedrockClient(Settings())

    with pytest.raises(ValueError, match="Filter reason: prompt"):
        client.generate_image("A lighthouse", tmp_path / "image.jpg", "16:9", "jpeg")


class FakeSession:
    def __init__(self, runtime: FakeRuntime) -> None:
        self.runtime = runtime

    def client(self, name: str) -> FakeRuntime:
        assert name == "bedrock-runtime"
        return self.runtime


class RejectedRuntime(FakeRuntime):
    def invoke_model(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {"body": FakeBody(json.dumps({"finish_reasons": ["Filter reason: prompt"]}))}
