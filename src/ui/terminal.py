from collections.abc import Mapping

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from src.domain.project import ProjectSnapshot
from src.domain.prompt import GrillingQuestion, OptimizedPrompt

console = Console()


def show_welcome() -> None:
    console.print(
        Panel.fit(
            "[bold]Describe an image.[/bold]\n"
            "I will ask a few questions to turn the idea into a Bedrock-ready prompt.",
            title="Prompt Image",
            border_style="cyan",
        )
    )


def collect_answers(questions: list[GrillingQuestion]) -> dict[str, str]:
    answers: dict[str, str] = {}
    for index, question in enumerate(questions, start=1):
        console.print(f"\n[bold cyan]{index}/{len(questions)}[/bold cyan] {question.question}")
        console.print(f"[dim]{question.reason}[/dim]")
        answers[question.id] = Prompt.ask("Your answer", console=console, default="No preference")
    return answers


def show_optimized_prompt(result: OptimizedPrompt) -> None:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Final prompt", Markdown(result.prompt))
    table.add_row("Negative prompt", result.negative_prompt or "—")
    table.add_row("Summary", result.summary)
    console.print(Panel(table, title="Optimized prompt", border_style="green", expand=False))


def show_project_snapshot(project: ProjectSnapshot) -> None:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Project", project.name)
    table.add_row("Technologies", ", ".join(project.technologies) or "None detected")
    table.add_row("Files in tree", str(len(project.tree)))
    table.add_row("Files analyzed", str(len(project.selected_files)))
    console.print(Panel(table, title="Scanned project", border_style="cyan", expand=False))


def show_answers(answers: Mapping[str, str]) -> None:
    if not answers:
        return
    table = Table(title="Grilling answers", show_lines=False)
    table.add_column("Question")
    table.add_column("Answer")
    for question_id, answer in answers.items():
        table.add_row(question_id, answer)
    console.print(table)
