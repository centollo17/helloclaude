from __future__ import annotations

import zipfile
from email.message import EmailMessage

import pytest
from conftest import make_docx, make_eml
from style_analyzer import extraction


def test_txt_and_md(tmp_path):
    for name in ("a.txt", "a.md"):
        path = tmp_path / name
        path.write_text("Buenos días a todos", encoding="utf-8")
        assert extraction.extract_text(path) == ("Buenos días a todos", None)


def test_latin1_text(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("El camión llegó", encoding="latin-1")
    text, reason = extraction.extract_text(path)
    assert reason is None
    assert "camión" in text


def test_docx(tmp_path):
    path = make_docx(tmp_path / "a.docx", ["Hola Ana", "Segundo párrafo"])
    assert extraction.extract_text(path) == ("Hola Ana\n\nSegundo párrafo", None)


def test_damaged_docx(tmp_path):
    path = tmp_path / "x.docx"
    path.write_bytes(b"not a zip")
    assert extraction.extract_text(path) == (None, "damaged file")


def test_eml_only_text_without_quotes(tmp_path):
    path = make_eml(tmp_path / "a.eml", "Asunto secreto", "Hola\n> citado\nGracias")
    text, reason = extraction.extract_text(path)
    assert reason is None
    assert "Hola" in text and "Gracias" in text
    assert "citado" not in text
    assert "Asunto" not in text


def test_pdf_without_reader(tmp_path, monkeypatch):
    path = tmp_path / "a.pdf"
    path.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(extraction, "_pdf_reader", lambda: None)
    assert extraction.extract_text(path) == (None, "no PDF reader")


def test_pdf_without_text(tmp_path, monkeypatch):
    path = tmp_path / "a.pdf"
    path.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(extraction, "_pdf_reader", lambda: lambda r: " \n\f")
    assert extraction.extract_text(path) == (None, "PDF without text")


def test_damaged_pdf(tmp_path, monkeypatch):
    def reader(path):
        raise ValueError("broken")

    path = tmp_path / "a.pdf"
    path.write_bytes(b"garbage")
    monkeypatch.setattr(extraction, "_pdf_reader", lambda: reader)
    assert extraction.extract_text(path) == (None, "damaged file")


def test_empty(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("", encoding="utf-8")
    assert extraction.extract_text(path) == (None, "empty")


def test_unsupported_format(tmp_path):
    path = tmp_path / "d.png"
    path.write_bytes(b"x")
    assert extraction.extract_text(path) == (None, "unsupported format")


def test_walk_skips_hidden_and_limits(tmp_path):
    tree = tmp_path / "tree"
    (tree / ".git").mkdir(parents=True)
    (tree / "sub").mkdir()
    for name in (".git/a.txt", ".hidden.txt", "b.txt", "sub/c.md", "d.png"):
        (tree / name).write_text("x", encoding="utf-8")
    assert extraction.walk_folder(tree) == ([tree / "b.txt", tree / "sub" / "c.md"], False)

    many = tmp_path / "many"
    many.mkdir()
    for i in range(5):
        (many / f"{i}.txt").write_text("x", encoding="utf-8")
    files, truncated = extraction.walk_folder(many, max_files=3)
    assert files == [many / f"{i}.txt" for i in range(3)]
    assert truncated is True
    assert extraction.walk_folder(many, max_files=5)[1] is False


def test_docx_breaks_and_tabs(tmp_path):
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    xml = (
        f'<w:document xmlns:w="{w}"><w:body><w:p>'
        '<w:pPr><w:tabs><w:tab w:val="left" w:pos="720"/></w:tabs></w:pPr>'
        "<w:r><w:t>Hola</w:t><w:br/><w:t>Ana</w:t><w:tab/><w:t>Luis</w:t>"
        "<w:cr/><w:t>Fin</w:t></w:r>"
        "</w:p></w:body></w:document>"
    )
    path = tmp_path / "a.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    assert extraction.extract_text(path) == ("Hola\nAna\tLuis\nFin", None)


@pytest.mark.parametrize("disposition", ["attachment", "inline"])
def test_eml_ignores_attached_emails(tmp_path, disposition):
    embedded = EmailMessage()
    embedded.set_content("TEXTO DE OTRA PERSONA")
    message = EmailMessage()
    message.set_content("mio")
    message.add_attachment(embedded, disposition=disposition)
    path = tmp_path / "a.eml"
    path.write_bytes(bytes(message))
    text, reason = extraction.extract_text(path)
    assert reason is None
    assert text.strip() == "mio"


def test_docx_bullets_and_numbering(tmp_path):
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    bullet = '<w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
    xml = (
        f'<w:document xmlns:w="{w}"><w:body>'
        "<w:p><w:r><w:t>Intro</w:t></w:r></w:p>"
        f"<w:p>{bullet}<w:r><w:t>uno</w:t></w:r></w:p>"
        f"<w:p>{bullet}<w:r><w:t>dos</w:t></w:r></w:p>"
        f"<w:p>{bullet}</w:p>"
        "</w:body></w:document>"
    )
    path = tmp_path / "a.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    text, _ = extraction.extract_text(path)
    assert [l for l in text.splitlines() if l] == ["Intro", "- uno", "- dos"]


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-le", "utf-16-be"])
def test_utf16_text_with_bom(tmp_path, encoding):
    path = tmp_path / "a.txt"
    bom = {"utf-16": b"", "utf-16-le": b"\xff\xfe", "utf-16-be": b"\xfe\xff"}[encoding]
    path.write_bytes(bom + "El camión llegó".encode(encoding))
    assert extraction.extract_text(path) == ("El camión llegó", None)


def test_cp1252_text(tmp_path):
    path = tmp_path / "a.md"
    path.write_bytes("“Hola” cuesta 5 € — vale".encode("cp1252"))
    text, reason = extraction.extract_text(path)
    assert reason is None
    assert text == "“Hola” cuesta 5 € — vale"


def test_walk_skips_failing_entries(tmp_path, monkeypatch):
    (tmp_path / "good.txt").write_text("x", encoding="utf-8")
    real = extraction.os.scandir

    class Broken:
        name = "broken.txt"

        def is_dir(self, follow_symlinks=True):
            raise OSError("no permission")

        def is_file(self, follow_symlinks=True):
            raise OSError("no permission")

    class Wrapper:
        def __init__(self, path):
            self._it = real(path)

        def __enter__(self):
            return list(self._it.__enter__()) + [Broken()]

        def __exit__(self, *exc):
            return self._it.__exit__(*exc)

    monkeypatch.setattr(extraction.os, "scandir", Wrapper)
    paths, truncated = extraction.walk_folder(tmp_path)
    assert [r.name for r in paths] == ["good.txt"]
    assert truncated is False
