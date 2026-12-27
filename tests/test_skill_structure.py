from __future__ import annotations

import importlib.util
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "helloclaude"
REFERENCES = SKILL / "references"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _sections(text: str) -> dict[str, str]:
    """Return {'## ' title: body up to the next '## '}."""
    sections = {}
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        title, _, body = part.partition("\n")
        sections[title.strip()] = body
    return sections


def _blocks() -> dict[str, str]:
    sections = _sections(_read(REFERENCES / "interview.md"))
    return {title: body for title, body in sections.items() if title.startswith("Block")}


def test_interview_has_six_blocks():
    blocks = _blocks()
    assert [title.split(" — ")[0] for title in blocks] == [f"Block {n}" for n in range(1, 7)]
    for title, body in blocks.items():
        assert re.search(r"^### Base questions\s*$", body, re.MULTILINE), title
        assert re.search(r"^### Branches\s*$", body, re.MULTILINE), title


def test_base_question_count():
    total = 0
    for title, body in _blocks().items():
        base = body.split("### Base questions")[1].split("### Branches")[0]
        count = len(re.findall(r"^\d+\. ", base, re.MULTILINE))
        assert 2 <= count <= 3, title
        total += count
    assert f"{total} in total" in _read(REFERENCES / "interview.md")
    skill = _read(SKILL / "SKILL.md")
    assert f"only the base questions ({total})" in skill
    assert f"({total} short questions" in skill


def test_privacy_sections():
    titles = set(_sections(_read(REFERENCES / "privacy.md")))
    assert titles == {
        "What we can promise", "Short offer", "Level 0", "Level 1", "Level 2", "Level 3",
        "Level 2 step by step", "Level 2 on your own", "Sensitive data",
        "Account privacy settings",
    }


def test_claude_runs_level_2_only_in_local_claude_code():
    privacy = _sections(_read(REFERENCES / "privacy.md"))
    assert "Only in Claude Code running locally" in privacy["Level 2 step by step"]
    assert "not you" in privacy["Level 2 on your own"]
    ladder = _read(SKILL / "SKILL.md").split("**Level 2:")[1][:500]
    assert "in Cowork" in " ".join(ladder.split())
    assert "It is not a local session" in " ".join(_read(SKILL / "SKILL.md").split())


def test_quoted_section_references_exist():
    titles = set()
    for path in SKILL.rglob("*.md"):
        titles |= set(_sections(_read(path)))
    text = " ".join(" ".join(_read(path).split()) for path in SKILL.rglob("*.md"))
    quoted = re.findall(r'`(?:references/)?[\w]+\.md`\)?, "([^"]+)"', text)
    assert len(quoted) >= 8
    for title in quoted:
        assert title.rstrip(".") in titles, title


def _frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    assert lines[0] == "---"
    pairs = (line.partition(": ") for line in lines[1 : lines.index("---", 1)])
    return {key: value for key, _, value in pairs}


def test_skill_frontmatter():
    data = _frontmatter(_read(SKILL / "SKILL.md"))
    assert data["name"] == SKILL.name == "helloclaude"
    assert 0 < len(data["description"]) <= 1024
    for phrase in ("set up my Claude", "configura mi Claude", "configurar meu Claude"):
        assert phrase in data["description"], phrase


def test_linked_files_exist():
    text = "".join(_read(path) for path in SKILL.rglob("*.md"))
    links = set(re.findall(r"(?:references|scripts)/[\w./-]+\.(?:md|py)", text))
    assert "scripts/analyze_style.py" in links
    assert {f"references/{path.name}" for path in REFERENCES.glob("*.md")} <= links
    for link in links:
        assert (SKILL / link).is_file(), link


def test_skill_sections_in_order():
    text = _read(SKILL / "SKILL.md")
    assert list(_sections(text)) == [
        "Language", "Getting started", "Interview", "Documents", "Profile review", "Delivery",
        "Update mode", "Non-negotiable rules",
    ]
    assert len(text.splitlines()) <= 400


def test_profile_format():
    text = _read(REFERENCES / "deliverables.md")
    template = text.split("**Exact format**")[1]
    assert "<!-- helloclaude profile v1 -->" in template
    for title in ("Work areas", "Style traits", "Sensitive data"):
        assert re.search(rf"^## {title}\s*$", template, re.MULTILINE), title
    assert "<!-- helloclaude profile v1 -->" in _read(SKILL / "SKILL.md")


def test_documented_flags_exist():
    help_text = _read(SKILL / "scripts" / "analyze_style.py")
    documented = set()
    for path in (*SKILL.rglob("*.md"), ROOT / "README.md", ROOT / "docs" / "design.md"):
        documented |= set(re.findall(r"--(?:output|lang|max-files|salida|idioma|max-archivos)", _read(path)))
    assert documented == {"--output", "--lang", "--max-files"}
    assert all(flag in help_text for flag in documented)


def test_package(tmp_path):
    spec = importlib.util.spec_from_file_location("package", ROOT / "tools" / "package.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    source = tmp_path / "helloclaude"
    shutil.copytree(SKILL, source)
    cache = source / "scripts" / "__pycache__"
    cache.mkdir(exist_ok=True)
    (cache / "x.cpython-311.pyc").write_bytes(b"x")
    (source / "loose.pyc").write_bytes(b"x")
    (source / ".DS_Store").write_bytes(b"x")
    (source / ".hidden").mkdir()
    (source / ".hidden" / "secret.txt").write_text("x", encoding="utf-8")
    personal = ("style-traits.md", "rasgos-estilo.md", "my-claude-profile.md",
                "mi-perfil-claude.md", "meu-perfil-claude.md")
    for name in personal:
        (source / name).write_text("x", encoding="utf-8")
        (source / "references" / name).write_text("x", encoding="utf-8")

    destination = module.build_zip(source, tmp_path / "dist" / "helloclaude.zip")

    with zipfile.ZipFile(destination) as archive:
        names = archive.namelist()
    assert "helloclaude/SKILL.md" in names
    assert "helloclaude/LICENSE" in names
    assert "helloclaude/scripts/analyze_style.py" in names
    for name in names:
        parts = name.split("/")
        assert parts[0] == "helloclaude", name
        assert "__pycache__" not in parts and not name.endswith(".pyc"), name
        assert not any(part.startswith(".") for part in parts), name
        assert parts[-1] not in personal, name


def test_plugin_manifests():
    plugin = json.loads(_read(ROOT / ".claude-plugin" / "plugin.json"))
    marketplace = json.loads(_read(ROOT / ".claude-plugin" / "marketplace.json"))
    assert plugin["name"] == marketplace["plugins"][0]["name"] == "helloclaude"
    assert marketplace["plugins"][0]["source"] == "./"
    assert "email" not in plugin["author"] and "email" not in marketplace["owner"]


def test_plugin_package(tmp_path):
    spec = importlib.util.spec_from_file_location("package", ROOT / "tools" / "package.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with zipfile.ZipFile(module.build_plugin(ROOT, tmp_path / "helloclaude.plugin")) as archive:
        names = archive.namelist()
    assert ".claude-plugin/plugin.json" in names
    assert "skills/helloclaude/SKILL.md" in names
    assert "skills/helloclaude/scripts/analyze_style.py" in names
    assert "LICENSE" in names
    allowed = (".claude-plugin/plugin.json", "LICENSE")
    assert all(n in allowed or n.startswith("skills/") for n in names)
    assert not any("__pycache__" in n for n in names)
