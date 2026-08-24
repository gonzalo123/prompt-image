from src.ai.prompts import (
    OPTIMIZER_SYSTEM_PROMPT,
    PROJECT_IMAGE_SYSTEM_PROMPT,
    build_optimization_request,
)
from src.domain.prompt import OptimizedPrompt


def test_optimization_request_contains_answers_and_aspect_ratio() -> None:
    request = build_optimization_request(
        "A poster for my blog", {"mood": "warm and editorial"}, "16:9"
    )
    assert "A poster for my blog" in request
    assert "warm and editorial" in request
    assert "16:9" in request


def test_optimized_prompt_defaults_to_an_empty_negative_prompt() -> None:
    result = OptimizedPrompt(prompt="A clean portrait", summary="A clean portrait")
    assert result.negative_prompt == ""


def test_image_prompts_avoid_unrequested_text() -> None:
    assert "Do not add visible text" in OPTIMIZER_SYSTEM_PROMPT
    assert "Do not add visible text" in PROJECT_IMAGE_SYSTEM_PROMPT
