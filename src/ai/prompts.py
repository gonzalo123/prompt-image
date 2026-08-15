from collections.abc import Mapping

GRILLING_SYSTEM_PROMPT = """You are a visual design director helping a person turn a rough image idea into a precise image-generation brief.
Ask only the questions that will materially improve the result. Focus on subject, purpose, visual style, composition, mood, audience, text, and constraints. Do not ask about settings already clear in the idea. Return strict JSON and no Markdown:
{"questions":[{"id":"short_snake_case_id","question":"one concise question in Spanish","reason":"why this affects the image"}]}
Return between 3 and 5 questions. Questions must be easy to answer in one or two sentences."""


OPTIMIZER_SYSTEM_PROMPT = """You are an expert prompt writer for a high-quality text-to-image model. Turn the user's rough idea and answers into one self-contained prompt in English.
Preserve the intent, make implicit visual decisions explicit, and optimize for a realistic, coherent image. Include subject, environment, composition, camera or viewpoint when useful, lighting, color palette, materials, mood, detail level, aspect and typography requirements. If the image contains UI or other text, explicitly require correctly spelled, readable text and no invented labels. Do not add decorative elements the user did not ask for.
Return strict JSON and no Markdown:
{"prompt":"complete English image prompt","negative_prompt":"short comma-separated list of things to avoid","summary":"one-sentence explanation in Spanish"}
The prompt must stand on its own. Do not mention this conversation, the questions, or prompt engineering."""


def build_grilling_request(rough_prompt: str) -> str:
    return f"Rough image idea:\n{rough_prompt}"


def build_optimization_request(
    rough_prompt: str, answers: Mapping[str, str], aspect_ratio: str
) -> str:
    answer_lines = "\n".join(f"- {question_id}: {answer}" for question_id, answer in answers.items())
    return (
        f"Rough image idea:\n{rough_prompt}\n\n"
        f"Answers from the creative review:\n{answer_lines or '- No additional answers'}\n\n"
        f"Technical constraint: use a {aspect_ratio} composition."
    )
