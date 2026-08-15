from collections.abc import Mapping

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from src.domain.prompt import GrillingQuestion, OptimizedPrompt

console = Console()


def show_welcome() -> None:
    console.print(
        Panel.fit(
            "[bold]Describe una imagen.[/bold]\n"
            "Te haré unas preguntas para convertir la idea en un prompt listo para Bedrock.",
            title="Prompt Image",
            border_style="cyan",
        )
    )


def collect_answers(questions: list[GrillingQuestion]) -> dict[str, str]:
    answers: dict[str, str] = {}
    for index, question in enumerate(questions, start=1):
        console.print(f"\n[bold cyan]{index}/{len(questions)}[/bold cyan] {question.question}")
        console.print(f"[dim]{question.reason}[/dim]")
        answers[question.id] = Prompt.ask("Tu respuesta", console=console, default="Sin preferencia")
    return answers


def show_optimized_prompt(result: OptimizedPrompt) -> None:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Prompt final", Markdown(result.prompt))
    table.add_row("Negative prompt", result.negative_prompt or "—")
    table.add_row("Resumen", result.summary)
    console.print(Panel(table, title="Prompt optimizado", border_style="green", expand=False))


def show_answers(answers: Mapping[str, str]) -> None:
    if not answers:
        return
    table = Table(title="Respuestas del grilling", show_lines=False)
    table.add_column("Pregunta")
    table.add_column("Respuesta")
    for question_id, answer in answers.items():
        table.add_row(question_id, answer)
    console.print(table)
