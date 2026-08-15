from src.ai.json_response import parse_json_object


def test_parse_json_object_accepts_markdown_fence() -> None:
    assert parse_json_object('```json\n{"questions": []}\n```') == {"questions": []}


def test_parse_json_object_extracts_json_from_model_preamble() -> None:
    assert parse_json_object('Here is the result:\n{"prompt": "a lighthouse"}') == {
        "prompt": "a lighthouse"
    }
