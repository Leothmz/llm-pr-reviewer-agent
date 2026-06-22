# llm-pr-reviewer-agent

CLI agent that reviews local git changes using Claude with tool use.

Instead of dumping a diff into a prompt, the model decides when to call
`get_diff` and `read_file` itself — fetching more file context only when the
diff alone isn't enough to judge a change. That's the agentic part: tool use
driven by the model, not a fixed pipeline.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # add your ANTHROPIC_API_KEY
```

## Usage

```bash
python pr_reviewer.py            # reviews working tree vs HEAD~1
python pr_reviewer.py main       # reviews working tree vs main
```

Output: one finding per line, `<severity> <file>:<line> <problem> -> <fix>`.

## Self-check

```bash
python test_pr_reviewer.py
```

Runs the tool-dispatch logic against a throwaway git repo. No network/LLM
calls — fast sanity check, not a full test suite.

## How it works

`pr_reviewer.py` gives Claude two tools (`get_diff`, `read_file`) and loops:
send messages -> if Claude requests a tool, run it and feed the result back ->
repeat until Claude returns a final text review. Same loop shape used by
real coding agents and copilots, just trimmed to one concrete task.
