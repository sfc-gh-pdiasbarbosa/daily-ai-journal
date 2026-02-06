---
name: daily-journal
description: "Generate daily AI usage journal from CoCo session history for leadership reporting. Use when: creating daily journal, summarizing today's AI usage, generating leadership report, documenting LLM efficiency gains. Triggers: daily journal, journal, leadership report, AI usage report, session summary, what did I do today."
---

# Daily Journal Generator

Generate leadership-ready daily journals documenting AI (Cortex Code CLI) usage and efficiency gains.

## When to Use

- End of day to document AI-assisted work
- When asked to create a journal or leadership report
- When user wants to summarize their CoCo sessions
- Triggers: "daily journal", "leadership report", "summarize my sessions", "what did I do today"

## Session Storage

CoCo sessions are stored at: `~/.snowflake/cortex/conversations/*.json`

### Session JSON Structure

Each session file contains:
- `title` - Session title (auto-generated or user-set)
- `session_id` - Unique identifier
- `created_at` / `last_updated` - ISO timestamps
- `working_directory` - Project path
- `connection_name` - Snowflake connection used
- `history` - Array of conversation exchanges
- `session_stats` - Tool usage statistics
- `summarization` - AI-generated summaries (if available)

## Workflow

### Step 1: Determine Target Date

**Ask user** (if not specified):
```
What date should I generate the journal for?
1. Today
2. Yesterday  
3. Specific date (YYYY-MM-DD)
```

Default to today's date if user says "daily journal" without specifying.

### Step 2: Find Sessions with ACTUAL Interactions on Target Date

**CRITICAL LIMITATION**: CoCo session files do NOT have per-message timestamps. This means:
- We cannot programmatically determine which specific day a message was sent
- A session worked on Feb 4 but also updated on Feb 5 will show `last_updated: Feb 5`
- Multi-day sessions require user confirmation

**Filtering Strategy**: Cast a WIDE net, then ask user to confirm.

```python
import json
from pathlib import Path

TARGET_DATE = "YYYY-MM-DD"  # Replace with actual target date
sessions_dir = Path.home() / ".snowflake/cortex/conversations"

candidates = []

for f in sessions_dir.glob("*.json"):
    if ".back." in f.name:
        continue
        
    with open(f) as fp:
        data = json.load(fp)
    
    created = data.get("created_at", "")[:10]
    updated = data.get("last_updated", "")[:10]
    title = data.get("title", "Untitled")
    
    # Skip if no timestamps
    if not created or not updated:
        continue
    
    # RULE 1: Session created on target date = DEFINITE include
    if created == TARGET_DATE:
        candidates.append({
            "title": title,
            "created": created,
            "updated": updated,
            "category": "NEW",
            "file": str(f)
        })
        continue
    
    # RULE 2: Session spans target date (created before, updated on or after)
    # This catches multi-day sessions where work MAY have been done on target date
    if created < TARGET_DATE and updated >= TARGET_DATE:
        candidates.append({
            "title": title,
            "created": created,
            "updated": updated,
            "category": "CONTINUED",
            "file": str(f)
        })

# Sort by category (NEW first) then by title
candidates.sort(key=lambda x: (0 if x["category"] == "NEW" else 1, x["title"]))

print(f"Sessions that MAY have had activity on {TARGET_DATE}:")
for i, c in enumerate(candidates, 1):
    print(f"{i}. [{c['category']}] {c['title'][:50]}")
    print(f"   Created: {c['created']} | Last updated: {c['updated']}")
```

**Filtering Rules:**

| Scenario | Action |
|----------|--------|
| `created_at` = target date | Include (NEW) |
| `created_at` < target date AND `last_updated` >= target date | Include as candidate (CONTINUED) - user must verify |
| `last_updated` < target date | Exclude |

**MANDATORY USER CONFIRMATION** (do not skip this step):

Present ALL candidates to the user:

```
I found these sessions that may have had interactions on [TARGET_DATE]:

NEW on [TARGET_DATE]:
1. [Session Title]
2. [Session Title]

CONTINUED (started earlier, may have work on [TARGET_DATE]):
3. [Session Title] - Created: [date], Updated: [date]
4. [Session Title] - Created: [date], Updated: [date]

Which sessions should I include in the journal?
- Enter numbers (e.g., "1,2,4")
- Or "all" to include everything
- Or "new" to include only NEW sessions
```

**Wait for user response before proceeding to Step 3.**

### Step 3: Extract Session Details

For each qualifying session, extract:

| Field | Source |
|-------|--------|
| Title | `data.title` |
| Created | `data.created_at` |
| Project | Last segment of `data.working_directory` |
| Connection | `data.connection_name` |
| User Messages | Filter `history` for `role: "user"`, exclude `<system-reminder>` content |
| Tools Used | `session_stats.tools.byName` keys |
| Lines Changed | `session_stats.files.totalLinesAdded/Removed` |
| AI Summary | `data.summarization[0].summary` (if available) |

### Step 4: Analyze and Categorize Work

For each session, determine:

1. **Task Type**: What category of work?
   - Documentation/Guide creation
   - Debugging/Troubleshooting
   - Code development
   - Data analysis
   - Configuration/Setup
   - Research/Learning

2. **AI Value**: How did CoCo help?
   - Fetched and synthesized documentation
   - Identified root causes quickly
   - Generated code/scripts
   - Automated repetitive tasks
   - Provided step-by-step guidance

3. **Time Savings Estimate**: Based on task complexity
   - Simple tasks: 15-30 minutes saved
   - Medium tasks: 1-2 hours saved
   - Complex tasks: 3-8+ hours saved

### Step 5: Generate Journal Report

**Output Format:**

```markdown
## Date: [Month Day, Year]

[1-2 sentence high-level summary of the day's AI-assisted work]

---

### AI Utilisation [N]: [Task Title]

**Task:** [What needed to be accomplished]

**What was done [today if multi-day session]:**
- [Specific accomplishment 1]
- [Specific accomplishment 2]

**How AI (Cortex Code CLI) helped:**
- [Specific AI contribution 1]
- [Specific AI contribution 2]
- [Specific AI contribution 3]

**Estimated time saved:** [X hours/minutes] compressed into [Y minutes] of interactive work

---

[Repeat for each session]

### Summary

**Sessions with interactions today:** [N]
**Primary value delivered:** [Brief summary]

**Areas for improvement:**
- [Any issues encountered]
- [Suggestions for better AI utilization]
```

## Stopping Points

- **After Step 1**: If date is ambiguous, confirm with user
- **After Step 4**: Present draft summary for user review before final formatting
- **After Step 5**: Ask if user wants to save to file or copy to clipboard

## Output Options

Ask user:
```
How would you like the journal output?
1. Display here (default)
2. Save to file (specify path)
3. Both
```

## Notes

- Focus on VALUE delivered, not just tasks completed
- Quantify time savings where possible
- Use professional language suitable for leadership
- Highlight efficiency gains from AI assistance
- Be honest about any limitations or areas for improvement encountered
