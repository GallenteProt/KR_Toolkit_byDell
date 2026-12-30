"""Read bundled Dell guidance and an optional local DayZ Knowledge Pack."""
from __future__ import annotations

import heapq
import json
import os
from pathlib import Path


SECTIONS = ("knowledge", "decisions", "examples", "sources")
DELL_SECTION = "dell"
DELL_DOCS = Path(__file__).resolve().with_name("knowledge-local")


def settings_file():
    directory = os.environ.get("LOCALAPPDATA")
    if directory:
        return Path(directory) / "KR DevToolkit by Dell" / "cli.json"
    return Path.home() / ".config" / "kr-devtoolkit-dell" / "cli.json"


def configured_root():
    override = os.environ.get("DAYZ_KNOWLEDGE_PACK_HOME")
    if override:
        return Path(override).expanduser().resolve()
    try:
        stored = json.loads(settings_file().read_text(encoding="utf-8"))["knowledge_root"]
    except (FileNotFoundError, KeyError):
        return None
    return Path(stored).expanduser().resolve()


def pack_root(path):
    root = path.expanduser().resolve() if path else configured_root()
    if root is None or not (root / "knowledge").is_dir():
        raise ValueError("Set DAYZ_KNOWLEDGE_PACK_HOME or run knowledge configure <pack directory>.")
    return root


def docs(root, sections):
    for section in sections:
        for file in sorted((root / section).rglob("*.md")):
            if file.is_file() and file.resolve().is_relative_to(root / section):
                yield file


def snippet(lines, first, last):
    return [{"line": index + 1, "text": lines[index]} for index in range(first, last)]


def _search_documents(root, sections, local_root):
    if root is not None:
        for file in docs(root, (section for section in sections if section in SECTIONS)):
            yield file, root, ""
    if local_root is not None and DELL_SECTION in sections:
        for file in sorted(local_root.rglob("*.md")):
            if file.is_file() and file.resolve().is_relative_to(local_root):
                yield file, local_root, f"{DELL_SECTION}/"


def _search_candidates(root, phrase, words, sections, context, local_root=None):
    exact_only = len(words) == 1 and phrase == words[0]
    for file, origin, prefix in _search_documents(root, sections, local_root):
        text = file.read_text(encoding="utf-8-sig")
        relative = None
        if exact_only:
            lines = text.splitlines()
            for index, line in enumerate(lines):
                if phrase in line.casefold():
                    best = (False, -1, index)
                    break
            else:
                continue
        else:
            folded = text.casefold()
            lower = None
            best = None
            if phrase in folded:
                lower = folded.splitlines()
                for index, line in enumerate(lower):
                    if phrase in line:
                        best = (False, -len(words), index)
                        break
            if best is None:
                if not any(word in folded for word in words):
                    continue
                relative = prefix + file.relative_to(origin).as_posix()
                relative_folded = relative.casefold()
                required_nearby = tuple(word for word in words if word not in relative_folded)
                # Nearby windows join lines with spaces, so a split query word
                # absent from the whole document cannot appear in any window.
                if any(word not in folded for word in required_nearby):
                    continue
                if lower is None:
                    lower = folded.splitlines()
                best = _fuzzy_rank(lower, words, required_nearby)
                if best is None:
                    continue
            lines = text.splitlines()
        index = best[2]
        if relative is None:
            relative = prefix + file.relative_to(origin).as_posix()
        yield (best[:2], relative, {
            "path": str(file), "relative_path": relative, "line": index + 1,
            "excerpt": snippet(lines, max(0, index - context), min(len(lines), index + context + 1)),
        })


def _fuzzy_rank(lower, words, required_nearby):
    best = None
    for index, line in enumerate(lower):
        if not any(word in line for word in words):
            continue
        matches = sum(word in line for word in words)
        rank = (True, -matches, index)
        if best is not None and rank >= best:
            continue
        if matches != len(words) and required_nearby:
            nearby = " ".join(lower[max(0, index - 2):index + 3])
            if not all(word in nearby for word in required_nearby):
                continue
        best = rank
        if matches == len(words):
            break
    return best


def search(root, query, section, limit, context, *, local_root=None):
    phrase = query.casefold()
    words = phrase.split()
    if not words:
        raise ValueError("Enter a non-empty search query.")
    sections = (*SECTIONS, DELL_SECTION) if section == "all" else (section,)
    candidates = _search_candidates(root, phrase, words, sections, context, local_root)
    return [hit[2] for hit in heapq.nsmallest(limit, candidates, key=lambda hit: hit[:2])]


def show(root, relative, first, count, *, local_root=None):
    if relative.anchor or not relative.parts:
        raise ValueError("Use a relative Markdown path returned by knowledge search.")
    section, *parts = relative.parts
    if section == DELL_SECTION and local_root is not None:
        boundary = local_root
    elif section in SECTIONS and root is not None:
        boundary = root / section
    else:
        raise ValueError("Use a relative Markdown path returned by knowledge search.")
    file = boundary.joinpath(*parts).resolve()
    if not file.is_relative_to(boundary) or file.suffix.casefold() != ".md":
        raise ValueError("The file must be a Markdown document inside a Knowledge section.")
    lines = file.read_text(encoding="utf-8-sig").splitlines()
    if first < 1 or first > len(lines):
        raise ValueError("The starting line is outside the document.")
    return {"path": str(file), "relative_path": relative.as_posix(),
            "excerpt": snippet(lines, first - 1, min(len(lines), first - 1 + count))}


def add_parser(commands):
    command = commands.add_parser("knowledge", help="Search bundled Dell and local DayZ documentation")
    command.add_argument("--root", type=Path, help="Override the locally configured Knowledge Pack")
    operations = command.add_subparsers(dest="knowledge_action", required=True)
    configure = operations.add_parser("configure", help="Save the local Knowledge Pack path")
    configure.add_argument("directory", type=Path)
    query = operations.add_parser("search", help="Find relevant documents with line-numbered excerpts")
    query.add_argument("query")
    query.add_argument("--section", choices=("all", DELL_SECTION, *SECTIONS), default="all")
    query.add_argument("--limit", type=int, choices=range(1, 21), default=8, metavar="1..20")
    query.add_argument("--context", type=int, choices=range(0, 6), default=1, metavar="0..5")
    read = operations.add_parser("show", help="Read part of a named Markdown document")
    read.add_argument("path", type=Path)
    read.add_argument("--line", type=int, default=1)
    read.add_argument("--lines", type=int, choices=range(1, 121), default=40, metavar="1..120")


def execute(args):
    if args.knowledge_action == "configure":
        root = pack_root(args.directory)
        path = settings_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"knowledge_root": str(root)}, indent=2) + "\n", encoding="utf-8")
        return {"knowledge_root": str(root), "settings": str(path)}
    if args.knowledge_action == "search":
        if args.section == DELL_SECTION:
            root = None
        elif args.section == "all":
            configured = args.root if args.root is not None else configured_root()
            root = pack_root(configured) if configured is not None else None
        else:
            root = pack_root(args.root)
        return search(root, args.query, args.section, args.limit, args.context, local_root=DELL_DOCS)
    if args.path.parts and args.path.parts[0] == DELL_SECTION:
        return show(None, args.path, args.line, args.lines, local_root=DELL_DOCS)
    return show(pack_root(args.root), args.path, args.line, args.lines)
