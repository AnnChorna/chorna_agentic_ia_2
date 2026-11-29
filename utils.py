from pathlib import Path


def build_file_tree(path: Path, prefix: str = "") -> str:
    entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name))

    lines = []

    for i, entry in enumerate(entries):
        is_last = i == len(entries) - 1
        connector = "└── " if is_last else "├── "

        lines.append(prefix + connector + entry.name)

        if entry.is_dir() and not entry.is_symlink():
            extension = "    " if is_last else "│   "

            subtree = build_file_tree(entry, prefix + extension)

            if subtree:
                lines.append(subtree)

    return "\n".join(lines)
