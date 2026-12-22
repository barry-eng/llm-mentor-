from pathlib import Path
from urllib.parse import unquote
import re

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "LLMMentor"
CONFIG = ROOT / "mkdocs.yml"
HASH_SUFFIX = re.compile(r"\s+[0-9a-f]{32}$", re.I)
LINK_RE = re.compile(r"\[([^]]+)\]\(([^)]+\.md)\)")


def display_name(path: Path) -> str:
    return HASH_SUFFIX.sub("", path.stem).strip()


def order_key(name: str):
    match = re.match(r"^(\d+)", name)
    return (int(match.group(1)) if match else 999, name.casefold())


def heading(path: Path) -> str:
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        match = re.match(r"^#\s+(.+?)\s*$", line)
        if match:
            return match.group(1).strip()
    return display_name(path)


def relative_doc_path(path: Path) -> str:
    return path.relative_to(DOCS).as_posix()


def linked_pages(index_file: Path):
    text = index_file.read_text(encoding="utf-8", errors="ignore")
    result = []
    seen = set()
    for label, raw_target in LINK_RE.findall(text):
        target = DOCS / unquote(raw_target.split("#", 1)[0])
        if not target.exists() or target.suffix.lower() != ".md":
            continue
        target = target.resolve()
        if target in seen:
            continue
        seen.add(target)
        label = re.sub(r"[*`]", "", label).strip()
        result.append((label or display_name(target), target))
    return result


def main():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    nav = [{"LLM Mentor": "index.md"}]
    linked = set()
    index_files = sorted(
        (path for path in DOCS.glob("*.md") if path.name != "index.md"),
        key=lambda path: order_key(display_name(path)),
    )

    for index_file in index_files:
        title = heading(index_file)
        children = [{title: relative_doc_path(index_file)}]
        linked.add(index_file.resolve())
        category_dir = next(
            (
                path
                for path in DOCS.iterdir()
                if path.is_dir() and display_name(path) == display_name(index_file)
            ),
            None,
        )

        ordered = linked_pages(index_file)
        for label, target in ordered:
            if target == index_file.resolve():
                continue
            children.append({label: relative_doc_path(target)})
            linked.add(target)

        if category_dir:
            for target in sorted(category_dir.rglob("*.md"), key=lambda path: path.as_posix().casefold()):
                if target.resolve() not in linked:
                    children.append({display_name(target): relative_doc_path(target)})
                    linked.add(target.resolve())

        nav.append({title: children})

    for target in sorted(DOCS.rglob("*.md"), key=lambda path: path.as_posix().casefold()):
        if target.name == "index.md" or target.resolve() in linked:
            continue
        nav.append({display_name(target): relative_doc_path(target)})

    config["nav"] = nav
    CONFIG.write_text(
        yaml.safe_dump(config, allow_unicode=True, sort_keys=False, width=160),
        encoding="utf-8",
    )
    print(f"Generated {len(nav)} top-level navigation entries")


if __name__ == "__main__":
    main()
