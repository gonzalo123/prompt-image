from pathlib import Path

from src.project.scanner import ProjectScanner


def test_scanner_selects_project_context_and_ignores_generated_or_secret_files(
    tmp_path: Path,
) -> None:
    (tmp_path / "README.md").write_text("A command line image generator", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'demo'", encoding="utf-8")
    source = tmp_path / "src" / "main.py"
    source.parent.mkdir()
    source.write_text("print('hello')", encoding="utf-8")
    (tmp_path / ".env").write_text("AWS_SECRET_ACCESS_KEY=do-not-forward", encoding="utf-8")
    generated = tmp_path / ".venv" / "lib.py"
    generated.parent.mkdir()
    generated.write_text("generated", encoding="utf-8")

    snapshot = ProjectScanner().scan(tmp_path)

    assert snapshot.name == tmp_path.name
    assert snapshot.technologies == ["Python"]
    assert "README.md" in snapshot.tree
    assert ".env" not in snapshot.tree
    assert all(file.path != ".env" for file in snapshot.selected_files)
    assert "print('hello')" in snapshot.to_prompt_context()


def test_scanner_excludes_secret_variants_and_secret_content(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("Safe project description", encoding="utf-8")
    source = tmp_path / "src"
    source.mkdir()
    (source / "main.py").write_text("print('safe')", encoding="utf-8")
    (source / ".env.production").write_text("AWS_SECRET_ACCESS_KEY=secret", encoding="utf-8")
    (source / "credentials.json").write_text('{"token": "secret"}', encoding="utf-8")
    (source / "settings.yaml").write_text("api_key: 'this-is-a-secret-value'", encoding="utf-8")

    snapshot = ProjectScanner().scan(tmp_path)

    assert all(".env.production" not in path for path in snapshot.tree)
    assert all("credentials.json" not in path for path in snapshot.tree)
    assert all(file.path in {"README.md", "src/main.py"} for file in snapshot.selected_files)


def test_scanner_does_not_follow_symlinks(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("Safe project description", encoding="utf-8")
    outside = tmp_path.parent / "outside-secret.py"
    outside.write_text("AWS_SECRET_ACCESS_KEY=secret", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "linked.py").symlink_to(outside)

    snapshot = ProjectScanner().scan(tmp_path)

    assert all(file.path != "src/linked.py" for file in snapshot.selected_files)
