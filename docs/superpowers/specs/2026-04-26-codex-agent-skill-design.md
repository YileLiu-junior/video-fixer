# codex-agent Skill — Design Spec

## Overview

A Claude Code skill that delegates coding tasks to Codex CLI. Claude acts as a "command tower": it strips conversational context, translates vague requirements into step-by-step instructions, enriches them with project-specific context, then invokes Codex via a wrapper script. Codex edits files directly in the current working directory. Claude reads `git diff` and reports a structured summary back to the user.

## Architecture

```
~/.claude/skills/codex-agent/
├── SKILL.md                   ← Claude instructions: when to delegate, how to optimize prompts, how to report

~/.codex/
├── codex-profiles.json        ← Profile configuration (model, system_prompt, sandbox, timeout)
└── codex-agent-wrapper.py     ← Read profile → assemble CLI args → exec codex
```

### Data Flow

```
User request / Claude decides to delegate
    → Claude optimizes prompt (strip + translate + enrich)
    → Bash: python ~/.codex/codex-agent-wrapper.py --profile <name> --prompt "<optimized>"
    → Wrapper reads profiles.json, assembles args as a list (no shell string interpolation)
    → codex exec [flags] "$full_prompt"
    → Codex edits files in current directory
    → stdout/stderr returned to Claude
    → Claude reads git diff → structured summary → user
```

## Profiles (`codex-profiles.json`)

```json
{
  "code": {
    "model": "claude-sonnet-4-6",
    "model_reasoning_effort": "high",
    "system_prompt": "You are a senior software engineer. Write production-quality, well-typed code. Follow the project's existing patterns. Add tests where applicable. Do not ask questions — if anything is ambiguous, make the most reasonable assumption and proceed.",
    "sandbox": "workspace-write",
    "timeout_s": 300
  },
  "debug": {
    "model": "o3",
    "model_reasoning_effort": "high",
    "system_prompt": "You are a debugging specialist. Find the root cause of the issue, explain it concisely, and propose a fix. Do not ask questions.",
    "sandbox": "read-only",
    "timeout_s": 120
  },
  "review": {
    "model": "claude-sonnet-4-6",
    "model_reasoning_effort": "high",
    "system_prompt": "Review the following code changes. Check for: type errors, edge cases, performance issues, and deviations from project patterns. Output a bullet-point list of issues found, or confirm the code is clean.",
    "sandbox": "read-only",
    "timeout_s": 120
  }
}
```

| Field | Maps to | Description |
|---|---|---|
| `model` | `-m` flag | Model selection |
| `model_reasoning_effort` | `-c model_reasoning_effort=...` | Reasoning depth (low/medium/high) |
| `system_prompt` | Prepended to user prompt | Role and behavioral instructions injected as prefix |
| `sandbox` | `--sandbox` flag | Sandbox level |
| `timeout_s` | `subprocess.run(timeout=N)` | Timeout protection |

Users can add/remove profiles freely. A missing profile falls back to `"code"`.

## Wrapper Script (`codex-agent-wrapper.py`)

### CLI Interface

```
python ~/.codex/codex-agent-wrapper.py --profile <name> --prompt "<instruction>"
```

### Core Logic

1. Parse `--profile` and `--prompt` arguments
2. Load `~/.codex/codex-profiles.json`
3. Look up the named profile (fallback to `"code"`)
4. Assemble `codex exec` arguments as a Python list (no `shell=True`)
5. Prepend `system_prompt` to the user prompt with a `---` separator
6. Execute via `subprocess.run(cmd_list, timeout=N, check=True)`
7. stdout/stderr pass through directly to the caller (Claude's Bash tool)

### Design Decisions

- **No `shell=True`**: Avoids shell interpretation of special characters in prompts
- **`timeout`**: Prevents hanging Codex processes
- **`check=True`**: Non-zero exit codes raise `CalledProcessError`, caught by Claude for error reporting
- **`shutil.which("codex")`**: Resolves path dynamically, no hardcoded paths
- **Profile fallback**: Unknown profiles fall back to `"code"` instead of crashing

## SKILL.md Behavior

### Trigger Methods

1. **User slash command**: `/codex <task description>` — directly triggers delegation
2. **Claude suggestion**: During conversation, Claude may suggest "This task might be better handled by Codex. Shall I delegate it?"

### Prompt Optimization (The "Command Tower")

Claude performs three transformations on the raw user request:

| Step | What it does | Example |
|---|---|---|
| **① Strip** | Remove irrelevant conversation history, extract core task | "加个排序功能" → core task extracted |
| **② Translate** | Convert vague requirements into concrete, step-by-step instructions with code locations | "Add stable sort by `priority` field in `src/data/processor.py`" |
| **③ Enrich** | Append project context (language, framework, code style, naming conventions) | "Python 3.12, type hints required, ruff linting, pytest in tests/" |

The result is a **self-contained prompt** that Codex can execute without needing any surrounding conversation.

### Result Reporting

After Codex finishes, Claude reads `git diff` and presents:

```
## Codex Execution Summary

### Files Modified
- `src/data/processor.py` (+15 lines) — new `sort_by_priority()` function

### Changes
- Lines 42-57: stable sort implementation using `sorted(..., key=...)`

### Notes
- No test file created (no tests/ directory exists yet)
```

### Error Handling

| Condition | Behavior |
|---|---|
| `CalledProcessError` (non-zero exit) | Show Codex stderr, analyze likely cause |
| `TimeoutExpired` | Tell user, suggest smaller task |
| `FileNotFoundError` (codex not found) | Prompt user to install Codex CLI |
| No diff after execution | Report "Codex ran but made no changes" |

## Constraints and Edge Cases

- **Sync blocking**: Claude waits for Codex to finish via the Bash tool. The Bash tool's timeout (default 120s, config up to 600s via the `timeout` parameter) must be ≥ the profile's `timeout_s`. SKILL.md should instruct Claude to pass `timeout=600000` (600s) when invoking the wrapper, and let the wrapper's internal timeout handle the actual cutoff.
- **Large diffs**: If Codex generates very large changes, the `git diff` output may be truncated. The skill should instruct Claude to summarize key changes rather than dump raw diff.
- **Codex not installed**: Graceful error with installation instructions.
- **Multiple Codex calls**: If a task naturally decomposes into independent subtasks, Claude can make multiple Codex calls and aggregate results.
