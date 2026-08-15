from pathlib import Path

from src.ai.bedrock_client import BedrockClient
from src.domain.prompt import OptimizedPrompt


class ImageGenerationService:
    """Coordinates prompt refinement and the final image request."""

    def __init__(self, bedrock: BedrockClient) -> None:
        self._bedrock = bedrock

    def optimize(
        self,
        rough_prompt: str,
        answers: dict[str, str],
        aspect_ratio: str,
        grilling: bool,
    ) -> OptimizedPrompt:
        if not grilling:
            return OptimizedPrompt(
                prompt=rough_prompt,
                summary="Se ha usado el prompt original sin pasar por el grilling.",
            )
        return self._bedrock.optimize_prompt(rough_prompt, answers, aspect_ratio)

    def generate(
        self,
        optimized_prompt: OptimizedPrompt,
        output_path: Path,
        aspect_ratio: str,
        output_format: str,
    ) -> Path:
        return self._bedrock.generate_image(
            prompt=optimized_prompt.prompt,
            negative_prompt=optimized_prompt.negative_prompt,
            output_path=output_path,
            aspect_ratio=aspect_ratio,
            output_format=output_format,
        )
