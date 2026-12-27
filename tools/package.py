"""Packages the skill into dist/helloclaude.zip, ready to upload to Claude."""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LICENSE = ROOT / "LICENSE"  # its terms require every copy to include it

# Files with someone's personal data: they must never travel inside the skill.
PERSONAL_FILES = {
    "style-traits.md",
    "rasgos-estilo.md",
    "my-claude-profile.md",
    "mi-perfil-claude.md",
    "meu-perfil-claude.md",
}


def _include(relative: Path) -> bool:
    if any(p.startswith(".") or p == "__pycache__" for p in relative.parts):
        return False
    return relative.suffix != ".pyc" and relative.name not in PERSONAL_FILES


def build_zip(source: Path, destination: Path) -> Path:
    """Compress the `source` folder, which becomes the root entry of the zip."""
    source = source.resolve()
    if not (source / "SKILL.md").is_file():
        raise FileNotFoundError(f"No SKILL.md in: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            if path.is_file() and _include(relative):
                zf.write(path, (Path(source.name) / relative).as_posix())
        zf.write(LICENSE, f"{source.name}/LICENSE")
    return destination


def build_plugin(root: Path, destination: Path) -> Path:
    """Compress the plugin manifest and its skills, with the manifest at the top level."""
    root = root.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(root / ".claude-plugin" / "plugin.json", ".claude-plugin/plugin.json")
        zf.write(LICENSE, "LICENSE")
        for path in sorted((root / "skills").rglob("*")):
            relative = path.relative_to(root)
            if path.is_file() and _include(relative):
                zf.write(path, relative.as_posix())
    return destination


def main() -> None:
    skill = build_zip(ROOT / "skills" / "helloclaude", ROOT / "dist" / "helloclaude.zip")
    plugin = build_plugin(ROOT, ROOT / "dist" / "helloclaude.plugin")
    print(f"Skill packaged in: {skill}\nPlugin packaged in: {plugin}")


if __name__ == "__main__":
    main()
