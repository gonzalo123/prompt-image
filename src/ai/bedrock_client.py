import base64
import json
from pathlib import Path
from typing import Any

import boto3

from src.ai.json_response import parse_json_object
from src.ai.prompts import (
    GRILLING_SYSTEM_PROMPT,
    OPTIMIZER_SYSTEM_PROMPT,
    PROJECT_IMAGE_SYSTEM_PROMPT,
    build_grilling_request,
    build_optimization_request,
    build_project_image_request,
)
from src.domain.project import ProjectSnapshot
from src.domain.prompt import GrillingQuestion, OptimizedPrompt
from src.settings import Settings


class BedrockClient:
    """Small adapter around Bedrock Converse and InvokeModel APIs."""

    def __init__(self, settings: Settings) -> None:
        session = boto3.Session(
            profile_name=settings.aws_profile,
            region_name=settings.aws_region,
        )
        self._runtime = session.client("bedrock-runtime")
        self._settings = settings

    def create_grilling_questions(self, rough_prompt: str) -> list[GrillingQuestion]:
        response = self._converse(
            model_id=self._settings.bedrock_text_model_id,
            system_prompt=GRILLING_SYSTEM_PROMPT,
            request=build_grilling_request(rough_prompt),
            max_tokens=1_200,
        )
        payload = parse_json_object(response)
        questions = payload.get("questions")
        if not isinstance(questions, list):
            raise ValueError("Bedrock did not return a questions list")
        return [GrillingQuestion.model_validate(question) for question in questions]

    def optimize_prompt(
        self, rough_prompt: str, answers: dict[str, str], aspect_ratio: str
    ) -> OptimizedPrompt:
        response = self._converse(
            model_id=self._settings.bedrock_text_model_id,
            system_prompt=OPTIMIZER_SYSTEM_PROMPT,
            request=build_optimization_request(rough_prompt, answers, aspect_ratio),
            max_tokens=2_000,
        )
        return OptimizedPrompt.model_validate(parse_json_object(response))

    def project_to_prompt(
        self, project: ProjectSnapshot, focus: str | None, aspect_ratio: str
    ) -> OptimizedPrompt:
        response = self._converse(
            model_id=self._settings.bedrock_text_model_id,
            system_prompt=PROJECT_IMAGE_SYSTEM_PROMPT,
            request=build_project_image_request(project, focus, aspect_ratio),
            max_tokens=2_500,
        )
        return OptimizedPrompt.model_validate(parse_json_object(response))

    def generate_image(
        self,
        prompt: str,
        output_path: Path,
        aspect_ratio: str,
        output_format: str,
        negative_prompt: str = "",
    ) -> Path:
        body: dict[str, Any] = {
            "prompt": prompt,
            "mode": "text-to-image",
            "aspect_ratio": aspect_ratio,
            "output_format": output_format,
        }
        if negative_prompt:
            body["negative_prompt"] = negative_prompt

        response = self._runtime.invoke_model(
            modelId=self._settings.bedrock_image_model_id,
            body=json.dumps(body).encode("utf-8"),
            contentType="application/json",
            accept="application/json",
        )
        payload = json.loads(response["body"].read())
        images = payload.get("images")
        if not isinstance(images, list) or not images or not isinstance(images[0], str):
            finish_reasons = payload.get("finish_reasons")
            if isinstance(finish_reasons, list) and finish_reasons:
                reasons = ", ".join(str(reason) for reason in finish_reasons)
                raise ValueError(f"Bedrock did not return an image: {reasons}")
            fields = ", ".join(sorted(str(field) for field in payload)) or "empty response"
            raise ValueError(f"Bedrock did not return an image (response fields: {fields})")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(base64.b64decode(images[0], validate=True))
        return output_path

    def _converse(
        self, model_id: str, system_prompt: str, request: str, max_tokens: int
    ) -> str:
        response = self._runtime.converse(
            modelId=model_id,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": request}]}],
            inferenceConfig={"temperature": 0.3, "maxTokens": max_tokens},
        )
        content = response.get("output", {}).get("message", {}).get("content", [])
        text_parts = [item["text"] for item in content if isinstance(item, dict) and "text" in item]
        if not text_parts:
            raise ValueError("Bedrock returned an empty text response")
        return "\n".join(text_parts)
