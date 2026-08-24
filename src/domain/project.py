from pydantic import BaseModel, Field


class ProjectFile(BaseModel):
    path: str = Field(min_length=1)
    content: str = Field(min_length=1)


class ProjectSnapshot(BaseModel):
    """A bounded, secret-aware description of a local project."""

    name: str = Field(min_length=1)
    technologies: list[str]
    tree: list[str]
    selected_files: list[ProjectFile]

    def to_prompt_context(self) -> str:
        tree = "\n".join(f"- {path}" for path in self.tree) or "- (empty project)"
        files = "\n\n".join(
            f"--- FILE: {file.path} ---\n{file.content}" for file in self.selected_files
        )
        return (
            "<project_snapshot>\n"
            f"Project name: {self.name}\n"
            f"Technologies: {', '.join(self.technologies) or 'unknown'}\n\n"
            f"Project tree:\n{tree}\n\n"
            f"Selected files:\n{files or '(no readable source files)'}\n"
            "</project_snapshot>"
        )
