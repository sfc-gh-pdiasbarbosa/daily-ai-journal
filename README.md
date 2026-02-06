# Daily AI Journal

A Cortex Code (CoCo) skill for generating daily AI usage journals from session history. Perfect for leadership reporting and documenting LLM efficiency gains.

## What it does

This skill scans your CoCo session files and generates a professional daily journal documenting:
- Tasks accomplished with AI assistance
- How AI helped with each task
- Estimated time savings
- Areas for improvement

## Installation

### Option 1: Global Installation (recommended)

Copy the skill to your CoCo skills directory:

```bash
mkdir -p ~/.snowflake/cortex/skills/daily-journal
cp SKILL.md ~/.snowflake/cortex/skills/daily-journal/
```

### Option 2: Project-level Installation

Copy to your project's `.cortex/skills/` directory:

```bash
mkdir -p .cortex/skills/daily-journal
cp SKILL.md .cortex/skills/daily-journal/
```

### Option 3: Remote Installation

Add to your `~/.snowflake/cortex/skills.json`:

```json
{
  "remote": [
    {
      "source": "https://github.com/sfc-gh-pdiasbarbosa/daily-ai-journal",
      "ref": "main",
      "skills": [{ "name": "daily-journal" }]
    }
  ]
}
```

## Usage

In any CoCo session, invoke the skill with:

```
$daily-journal
```

Or include context in your prompt:

```
$daily-journal generate my journal for yesterday
```

### Triggers

The skill responds to phrases like:
- "daily journal"
- "leadership report"
- "summarize my sessions"
- "what did I do today"
- "AI usage report"

## Output Example

```markdown
## Date: February 4, 2026

Productive day leveraging AI assistance for performance analysis and documentation tasks.

---

### AI Utilisation 1: Performance Issue Investigation

**Task:** Investigate slow query performance for customer database

**What was done:**
- Analyzed table clustering strategies
- Compared clustering depth metrics
- Recommended optimal clustering key

**How AI (Cortex Code CLI) helped:**
- Executed clustering analysis functions
- Synthesized Snowflake documentation on clustering best practices
- Generated comparison reports

**Estimated time saved:** 3 hours compressed into 25 minutes of interactive work

---

### Summary

**Sessions with interactions today:** 3
**Primary value delivered:** Performance optimization and technical documentation
```

## How it Works

1. Scans `~/.snowflake/cortex/conversations/*.json` for session files
2. Filters sessions by target date (handles multi-day sessions)
3. Extracts session metadata, history, and tool usage statistics
4. Presents candidates for user confirmation
5. Generates formatted journal report

### Session Filtering Logic

| Scenario | Action |
|----------|--------|
| Session created on target date | Include (NEW) |
| Session spans target date (created before, updated on/after) | Include as candidate (CONTINUED) |
| Session last updated before target date | Exclude |

**Note:** CoCo sessions don't have per-message timestamps, so multi-day sessions require user confirmation.

## Files in this Repository

- `SKILL.md` - The CoCo skill definition
- `cortex_session_reader.py` - Reference script for parsing session files
- `cortex_daily_report.py` - Standalone report generation script

## Requirements

- Snowflake Cortex Code CLI (CoCo)
- Session history in `~/.snowflake/cortex/conversations/`

## License

MIT
