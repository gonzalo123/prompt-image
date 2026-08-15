from src.ai.prompts import build_optimization_request
from src.domain.prompt import OptimizedPrompt


def test_optimization_request_contains_answers_and_aspect_ratio() -> None:
    request = build_optimization_request(
        "A poster for my blog", {"mood": "warm and editorial"}, "16:9"
    )
    assert "A poster for my blog" in request
    assert "warm and editorial" in request
    assert "16:9" in request


def test_optimized_prompt_defaults_to_an_empty_negative_prompt() -> None:
    result = OptimizedPrompt(prompt="A clean portrait", summary="Retrato limpio")
    assert result.negative_prompt == ""
