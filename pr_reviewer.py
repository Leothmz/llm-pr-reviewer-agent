#!/usr/bin/env python3
"""CLI agent that reviews local git changes using Claude with tool use.

Usage:
    python pr_reviewer.py [base_ref]

base_ref defaults to HEAD~1 (compares against the previous commit).
Requires ANTHROPIC_API_KEY in the environment.
"""
import os
import subprocess
import sys

import anthropic

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")

SYSTEM_PROMPT = (
    "You are a senior code reviewer. Use the available tools to fetch the diff "
    "and, if needed, read full files for context. Report findings as a flat list, "
    "one per line, formatted as: <severity: critical|warning|nit> <file>:<line> "
    "<problem> -> <fix>. Skip praise and formatting nits that don't change behavior."
)

TOOLS = [
    {
        "name": "get_diff",
        "description": "Get the unified git diff between a base ref and the working tree.",
        "input_schema": {
            "type": "object",
            "properties": {"base": {"type": "string", "description": "git ref, e.g. main or HEAD~1"}},
            "required": ["base"],
        },
    },
    {
        "name": "read_file",
        "description": "Read the full contents of a file in the repo for context beyond the diff.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
]


def run_tool(name: str, tool_input: dict, repo_path: str = ".") -> str:
    if name == "get_diff":
        result = subprocess.run(
            ["git", "diff", tool_input["base"]],
            cwd=repo_path, capture_output=True, text=True,
        )
        return result.stdout or result.stderr or "(no changes)"
    if name == "read_file":
        path = os.path.join(repo_path, tool_input["path"])
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except OSError as e:
            return f"error reading {path}: {e}"
    return f"unknown tool: {name}"


def review(base: str = "HEAD~1", repo_path: str = ".") -> str:
    client = anthropic.Anthropic()
    messages = [{
        "role": "user",
        "content": f"Review the changes between '{base}' and the working tree. "
                    "Use get_diff first, then read_file for any context you need.",
    }]
    while True:
        resp = client.messages.create(
            model=MODEL, max_tokens=2048, system=SYSTEM_PROMPT,
            tools=TOOLS, messages=messages,
        )
        messages.append({"role": "assistant", "content": resp.content})
        tool_uses = [b for b in resp.content if b.type == "tool_use"]
        if not tool_uses:
            return "".join(b.text for b in resp.content if b.type == "text")
        messages.append({
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": tu.id, "content": run_tool(tu.name, tu.input, repo_path)}
                for tu in tool_uses
            ],
        })


if __name__ == "__main__":
    base_ref = sys.argv[1] if len(sys.argv) > 1 else "HEAD~1"
    print(review(base_ref))
