from pydantic import BaseModel, Field


class GrillingQuestion(BaseModel):
    """A short question that removes one meaningful ambiguity from an image idea."""

    id: str = Field(min_length=1, max_length=40)
    question: str = Field(min_length=1, max_length=300)
    reason: str = Field(min_length=1, max_length=300)


class OptimizedPrompt(BaseModel):
    """The model-ready image prompt and optional negative constraints."""

    prompt: str = Field(min_length=1)
    negative_prompt: str = ""
    summary: str = Field(min_length=1, max_length=500)
