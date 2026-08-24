from src.ai.prompts import build_project_image_request
from src.domain.project import ProjectFile, ProjectSnapshot


def test_project_image_request_contains_project_evidence_and_focus() -> None:
    project = ProjectSnapshot(
        name="demo",
        technologies=["Python"],
        tree=["README.md", "src/main.py"],
        selected_files=[
            ProjectFile(path="README.md", content="Find repeated guitar loops")
        ],
    )

    request = build_project_image_request(
        project, "the musical discovery aspect", "16:9"
    )

    assert "demo" in request
    assert "Find repeated guitar loops" in request
    assert "the musical discovery aspect" in request
    assert "16:9" in request


def test_project_image_system_prompt_requires_project_specific_visual_evidence() -> (
    None
):
    from src.ai.prompts import PROJECT_IMAGE_SYSTEM_PROMPT

    assert (
        "at least three project-specific visual anchors" in PROJECT_IMAGE_SYSTEM_PROMPT
    )
    assert "one hundred unrelated software projects" in PROJECT_IMAGE_SYSTEM_PROMPT
    assert "one narrative moment, not a collage" in PROJECT_IMAGE_SYSTEM_PROMPT
    assert "generic laptop scene" in PROJECT_IMAGE_SYSTEM_PROMPT
