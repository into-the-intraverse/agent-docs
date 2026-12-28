"""A throwaway copy of a project in which one agent at a time works."""
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

AUTHOR = ["-c", "user.name=race", "-c", "user.email=1394349+into-the-intraverse@users.noreply.github.com"]


@dataclass(frozen=True)
class Workspace:
    root: Path

    @classmethod
    def create(cls, root: Path, parts: dict[str, Path]) -> "Workspace":
        """`parts`: subfolder of the copy -> folder to copy there."""
        root.mkdir(parents=True)
        for place, source in parts.items():
            shutil.copytree(source, root / place, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
        space = cls(root)
        space._git("init", "-q", "-b", "master")
        space._git("config", "core.autocrlf", "false")
        space._git("config", "core.longpaths", "true")
        space._git("add", "-A", "-f")
        space._git(*AUTHOR, "commit", "-q", "--no-verify", "-m", "snapshot")
        return space

    def _git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True,
                              encoding="utf-8", errors="replace").stdout

    def changes(self) -> tuple[dict[str, str], dict[str, str]]:
        """Full new text and added lines of every new or edited file."""
        self._git("add", "-A", "-f")
        names = self._git("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=AM", "-z")
        changed, added = {}, {}
        for name in filter(None, names.split("\0")):
            changed[name] = (self.root / name).read_text(encoding="utf-8", errors="replace")
            lines = self._git("diff", "--cached", "--no-renames", "-U0", "--", name).split("\n")
            start = next((i for i, line in enumerate(lines) if line.startswith("@@")), len(lines))
            added[name] = "\n".join(line[1:].rstrip("\r") for line in lines[start:] if line.startswith("+"))
        return changed, added

    def diff(self, limit: int = 80_000) -> str:
        self._git("add", "-A", "-f")
        text = self._git("diff", "--cached", "--no-renames", "-U2")
        return text if len(text) <= limit else text[:limit] + f"\n[cut, {len(text)} characters in all]"

    def reset(self) -> None:
        self._git("reset", "-q", "--hard")
        self._git("clean", "-fdxq")
