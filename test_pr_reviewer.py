"""Self-check for the tool dispatch logic (no network/LLM calls)."""
import subprocess
import tempfile
from pathlib import Path

from pr_reviewer import run_tool


def _init_repo(tmp: Path):
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=tmp, check=True)
    (tmp / "a.py").write_text("x = 1\n")
    subprocess.run(["git", "add", "."], cwd=tmp, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=tmp, check=True)
    (tmp / "a.py").write_text("x = 2\n")


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _init_repo(tmp)

        diff = run_tool("get_diff", {"base": "HEAD"}, repo_path=str(tmp))
        assert "x = 2" in diff, "get_diff should show the uncommitted change"

        content = run_tool("read_file", {"path": "a.py"}, repo_path=str(tmp))
        assert content == "x = 2\n", "read_file should return current file contents"

        missing = run_tool("read_file", {"path": "missing.py"}, repo_path=str(tmp))
        assert "error reading" in missing, "read_file should report missing files, not raise"

        unknown = run_tool("nope", {}, repo_path=str(tmp))
        assert unknown == "unknown tool: nope"

    print("all checks passed")


if __name__ == "__main__":
    main()
