
import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

LANGUAGES = {
    ".cs": "C#",
    ".java": "Java",
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".php": "PHP",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".vue": "Vue",
}

IGNORED_DIRECTORIES = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "bin",
    "obj",
    "vendor",
    "__pycache__",
    ".venv",
    "coverage",
}

FRAMEWORK_MARKERS = {
    "angular.json": "Angular",
    "next.config.js": "Next.js",
    "next.config.ts": "Next.js",
    "next.config.mjs": "Next.js",
    "manage.py": "Possível Django",
    "artisan": "Possível Laravel",
}

MANIFESTS = {
    "package.json",
    "pom.xml",
    "build.gradle",
    "requirements.txt",
    "pyproject.toml",
    "composer.json",
    "go.mod",
    "Cargo.toml",
    "Dockerfile",
}

SYMBOL_PATTERN = re.compile(
    r"\b(class|interface|enum|struct|def|function|record)"
    r"\s+([A-Za-z_]\w*)"
)


def project_files(root):
    result = subprocess.run(
        [
            "git", "-C", str(root),
            "ls-files", "-z",
            "--cached", "--others",
            "--exclude-standard"
        ],
        capture_output=True
    )

    if result.returncode == 0:
        candidates = (
            root / name
            for name in set(
                result.stdout.decode(
                    "utf-8", errors="replace"
                ).split("\0")
            )
            if name
        )
    else:
        candidates = root.rglob("*")

    for path in candidates:
        if not path.is_file() or path.is_symlink():
            continue

        relative = path.relative_to(root)

        if any(
            part in IGNORED_DIRECTORIES
            for part in relative.parts
        ):
            continue

        if not path.resolve().is_relative_to(root):
            continue

        yield path


def discover(root):
    languages = Counter()
    directories = Counter()
    frameworks = set()
    manifests = []
    file_count = 0

    for path in project_files(root):
        relative = path.relative_to(root)
        file_count += 1

        language = LANGUAGES.get(path.suffix)

        if language:
            languages[language] += 1

        if len(relative.parts) > 1:
            directories[relative.parts[0]] += 1

        if path.name in FRAMEWORK_MARKERS:
            frameworks.add(FRAMEWORK_MARKERS[path.name])

        if (
            path.name in MANIFESTS
            or path.suffix in {".csproj", ".sln"}
        ):
            manifests.append(str(relative))

    return {
        "level": 0,
        "total_files": file_count,
        "languages": dict(languages.most_common()),
        "framework_indicators": sorted(frameworks),
        "directories": dict(directories.most_common()),
        "manifests": sorted(manifests),
        "next_step": "Inspect manifests and map architecture"
    }


def read_lines(path):
    if path.suffix not in LANGUAGES:
        raise ValueError("Unsupported source file")

    if path.stat().st_size > 2_000_000:
        raise ValueError("Source file exceeds size limit")

    return path.read_text(
        encoding="utf-8", errors="replace"
    ).splitlines()


def symbols(root, path):
    lines = read_lines(path)
    results = []

    for number, line in enumerate(lines, start=1):
        for match in SYMBOL_PATTERN.finditer(line):
            results.append({
                "type": match.group(1),
                "name": match.group(2),
                "line": number
            })

    return {
        "level": 2,
        "file": str(path.relative_to(root)),
        "analysis": "heuristic",
        "symbols": results
    }


def inspect(root, path, start, end):
    if start < 1 or end < start:
        raise ValueError("Invalid line range")

    if end - start + 1 > 150:
        raise ValueError("Maximum of 150 lines per request")

    lines = read_lines(path)

    return {
        "level": 3,
        "file": str(path.relative_to(root)),
        "start": start,
        "end": min(end, len(lines)),
        "content": [
            {"line": index + 1, "code": lines[index]}
            for index in range(start - 1, min(end, len(lines)))
        ]
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["discover", "symbols", "inspect"]
    )
    parser.add_argument("--root", default=".")
    parser.add_argument("--file")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=100)

    args = parser.parse_args()
    root = Path(args.root).resolve()

    if args.command == "discover":
        result = discover(root)
    else:
        if not args.file:
            parser.error("--file is required")

        path = (root / args.file).resolve()

        if not path.is_relative_to(root):
            parser.error("File is outside the project")

        if args.command == "symbols":
            result = symbols(root, path)
        else:
            result = inspect(
                root, path, args.start, args.end
            )

    print(json.dumps(
        result, indent=2, ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
