from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import make_docx

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "helloclaude" / "scripts" / "analyze_style.py"

TEXT = (
    "Hola Marta,\n\n"
    "Te escribo para contarte que ya está lista la propuesta que nos pediste para el proyecto "
    "de logística, y creo que puede quedar muy bien.\n\n"
    "- Revisar el calendario\n\n"
    "Un abrazo\nAna\n"
)

SENTENCE = "El presupuesto confidencial de Acme asciende a 48.000 euros."


def run(*args, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        capture_output=True,
        encoding="utf-8",
        cwd=cwd,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    target = tmp_path / "docs"
    target.mkdir()
    return target


def populate(folder: Path) -> None:
    for n in range(3):
        (folder / f"email{n}.txt").write_text(TEXT, encoding="utf-8")
    make_docx(folder / "note.docx", ["Informe", TEXT])


def test_cli_ok(folder, tmp_path):
    populate(folder)
    r = run(folder, "--lang", "es", cwd=tmp_path)
    report = folder / "style-traits.md"
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        f"Informe guardado en: {report}",
        "Archivos leídos: 4",
        "Archivos saltados: 0",
    ]
    assert r.stderr == ""
    content = report.read_text(encoding="utf-8")
    assert "## Rasgos de estilo" in content
    assert "## Términos frecuentes" in content
    assert "## Resumen" in content
    assert "nombres de personas o de clientes" in content
    assert "- logística" in content
    assert "- Frases" in content


def test_privacy_no_sentences_leaked(folder, tmp_path):
    populate(folder)
    (folder / "secret.txt").write_text(SENTENCE, encoding="utf-8")
    r = run(folder, "--lang", "es", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    report = (folder / "style-traits.md").read_text(encoding="utf-8")
    for output in (r.stdout, r.stderr, report):
        assert "48.000" not in output
        assert "presupuesto confidencial" not in output.lower()
        assert SENTENCE not in output
        assert "ya está lista la propuesta" not in output
    assert "Rasgos" not in r.stdout


def test_cli_no_documents(folder, tmp_path):
    (folder / "a.png").write_bytes(b"\x89PNG")
    r = run(folder, "--lang", "es", cwd=tmp_path)
    assert r.returncode == 1
    assert "No se ha podido leer ningún documento." in r.stdout
    assert not (folder / "style-traits.md").exists()


def test_cli_missing_folder(tmp_path):
    r = run(tmp_path / "missing", cwd=tmp_path)
    assert r.returncode == 2
    assert r.stdout == ""


def test_cli_unwritable_destination(folder, tmp_path):
    populate(folder)
    blocker = tmp_path / "occupied"
    blocker.write_text("x", encoding="utf-8")
    r = run(folder, "--output", blocker / "report.md", cwd=tmp_path)
    assert r.returncode == 3
    assert "--output" in r.stderr
    assert r.stdout == ""


def test_cli_skipped_by_reason(folder, tmp_path):
    (folder / "broken.docx").write_bytes(b"this is not a zip")
    (folder / "good.txt").write_text(TEXT, encoding="utf-8")
    r = run(folder, "--lang", "es", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "Archivos leídos: 1" in r.stdout
    assert "Archivos saltados: 1" in r.stdout
    assert "  - archivo dañado: 1" in r.stdout


def test_cli_previous_report_is_neither_analyzed_nor_counted(folder, tmp_path):
    populate(folder)
    assert run(folder, "--lang", "es", "--max-files", 4, cwd=tmp_path).returncode == 0
    first = (folder / "style-traits.md").read_text(encoding="utf-8")
    r = run(folder, "--lang", "es", "--max-files", 4, cwd=tmp_path)
    assert "Archivos leídos: 4" in r.stdout
    assert "Límite" not in r.stdout
    assert (folder / "style-traits.md").read_text(encoding="utf-8") == first


def test_cli_report_with_the_former_name_is_skipped(folder, tmp_path):
    populate(folder)
    (folder / "rasgos-estilo.md").write_text(TEXT, encoding="utf-8")
    r = run(folder, "--output", tmp_path / "report.md", cwd=tmp_path)
    assert "Files read: 4" in r.stdout


def test_cli_limit(folder, tmp_path):
    populate(folder)
    r = run(folder, "--lang", "es", "--max-files", 2, cwd=tmp_path)
    assert "Archivos leídos: 2" in r.stdout
    assert "Límite alcanzado: se analizaron los primeros 2 archivos." in r.stdout


@pytest.mark.parametrize(
    "lang, heading", [("en", "## Style traits"), ("pt", "## Traços de estilo")]
)
def test_report_language(folder, tmp_path, lang, heading):
    populate(folder)
    output = tmp_path / "report.md"
    r = run(folder, "--lang", lang, "--output", output, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert heading in output.read_text(encoding="utf-8")


def test_lang_defaults_to_english(folder, tmp_path):
    populate(folder)
    r = run(folder, cwd=tmp_path)
    report = folder / "style-traits.md"
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        f"Report saved to: {report}",
        "Files read: 4",
        "Files skipped: 0",
    ]
    assert "## Style traits" in report.read_text(encoding="utf-8")


def test_cli_unexpected_error_without_content(folder, monkeypatch):
    import io

    import analyze_style

    populate(folder)

    def fail(_texts):
        raise ValueError("SECRET " + SENTENCE)

    monkeypatch.setattr(analyze_style, "compute_metrics", fail)
    output, errors = io.StringIO(), io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(sys, "stderr", errors)
    code = analyze_style.main([str(folder)])
    assert code == 4
    assert errors.getvalue() == analyze_style.ERROR_MESSAGE + "\n"
    assert "SECRET" not in output.getvalue() + errors.getvalue()
    assert "email" not in output.getvalue() + errors.getvalue()


@pytest.mark.parametrize(
    "lang, line, notice",
    [("en", "Report saved to: ", "Small sample"), ("pt", "Relatório guardado em: ", "Amostra pequena")],
)
def test_screen_language_and_sample_notice(folder, tmp_path, lang, line, notice):
    (folder / "a.txt").write_text(TEXT, encoding="utf-8")
    r = run(folder, "--lang", lang, cwd=tmp_path)
    assert r.stdout.startswith(line)
    assert "Archivos" not in r.stdout
    assert notice in (folder / "style-traits.md").read_text(encoding="utf-8")


def test_output_can_be_a_folder(folder, tmp_path):
    populate(folder)
    other = tmp_path / "other"
    other.mkdir()
    r = run(folder, "--output", other, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert (other / "style-traits.md").is_file()
