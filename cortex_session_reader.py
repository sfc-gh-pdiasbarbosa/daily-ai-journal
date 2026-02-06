#!/usr/bin/env python3
"""
Cortex CLI Session Reader

Reads and summarizes Cortex Code CLI session history from local storage.
Sessions are stored in ~/.snowflake/cortex/conversations/

Usage:
    python cortex_session_reader.py                    # Last 7 days
    python cortex_session_reader.py --days 30         # Last 30 days
    python cortex_session_reader.py --since 2026-01-28  # Since specific date
    python cortex_session_reader.py --json            # Output as JSON
"""

import json
import os
import argparse
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict


def get_sessions_dir() -> Path:
    """Get the Cortex CLI conversations directory."""
    return Path.home() / ".snowflake/cortex/conversations"


def parse_session_file(filepath: Path) -> dict | None:
    """Parse a single session JSON file and extract key information."""
    try:
        with open(filepath) as fp:
            data = json.load(fp)
        
        mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
        
        session = {
            'file': str(filepath),
            'file_size': filepath.stat().st_size,
            'modified': mtime,
            'modified_str': mtime.strftime('%Y-%m-%d %H:%M'),
            'title': data.get('title', 'Untitled'),
            'session_id': data.get('session_id', 'N/A'),
            'created_at': data.get('created_at'),
            'last_updated': data.get('last_updated'),
            'working_directory': data.get('working_directory', 'N/A'),
            'connection_name': data.get('connection_name'),
            'exchanges': len(data.get('history', [])),
        }
        
        # Extract project name from working directory
        if session['working_directory'] and session['working_directory'] != 'N/A':
            session['project'] = session['working_directory'].split('/')[-1]
        else:
            session['project'] = 'N/A'
        
        # Get session stats
        stats = data.get('session_stats', {})
        if stats:
            tools = stats.get('tools', {})
            session['tool_calls'] = tools.get('totalCalls', 0)
            session['tool_success'] = tools.get('totalSuccess', 0)
            session['tool_fail'] = tools.get('totalFail', 0)
            session['tool_duration_ms'] = tools.get('totalDurationMs', 0)
            session['tools_used'] = list(tools.get('byName', {}).keys())
            
            files_stats = stats.get('files', {})
            session['lines_added'] = files_stats.get('totalLinesAdded', 0)
            session['lines_removed'] = files_stats.get('totalLinesRemoved', 0)
            
            subagents = stats.get('subagents', {})
            session['subagents_spawned'] = subagents.get('totalSpawned', 0)
        else:
            session['tool_calls'] = 0
            session['tools_used'] = []
            session['lines_added'] = 0
            session['lines_removed'] = 0
            session['subagents_spawned'] = 0
        
        # Get summarization if available
        summ = data.get('summarization', [])
        if summ and isinstance(summ, list) and len(summ) > 0:
            if isinstance(summ[0], dict):
                session['summary'] = summ[0].get('summary', '')
        else:
            session['summary'] = ''
        
        # Extract user requests from history
        user_requests = []
        for item in data.get('history', []):
            role = item.get('role', '')
            if role in ['user', 'human']:
                content = item.get('content', [])
                if isinstance(content, str):
                    if not content.startswith('<system-reminder>') and len(content.strip()) > 10:
                        user_requests.append(content[:500])
                elif isinstance(content, list):
                    for c in content:
                        if isinstance(c, dict) and c.get('type') == 'text':
                            text = c.get('text', '')
                            if not text.startswith('<system-reminder>') and len(text.strip()) > 10:
                                user_requests.append(text[:500])
        session['user_requests'] = user_requests
        
        return session
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return None


def get_sessions(since: datetime = None, days: int = 7) -> list[dict]:
    """Get all sessions since a given date or within the last N days."""
    sessions_dir = get_sessions_dir()
    
    if since is None:
        since = datetime.now() - timedelta(days=days)
    
    sessions = []
    
    for root, dirs, files in os.walk(sessions_dir):
        for f in files:
            if f.endswith('.json'):
                filepath = Path(root) / f
                try:
                    mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
                    if mtime >= since:
                        session = parse_session_file(filepath)
                        if session:
                            sessions.append(session)
                except Exception as e:
                    print(f"Error checking {filepath}: {e}")
    
    # Sort by modified date
    sessions.sort(key=lambda x: x['modified'])
    return sessions


def group_by_date(sessions: list[dict]) -> dict[str, list[dict]]:
    """Group sessions by date."""
    grouped = defaultdict(list)
    for s in sessions:
        date_key = s['modified'].strftime('%Y-%m-%d')
        grouped[date_key].append(s)
    return dict(grouped)


def summarize_with_cortex(text: str, max_words: int = 200, connection: str = None) -> str:
    """
    Use Snowflake Cortex LLM to summarize text to max_words or fewer.
    
    Args:
        text: The text to summarize
        max_words: Maximum number of words in the output
        connection: Snowflake connection name (optional)
    
    Returns:
        Summarized text with <= max_words words
    """
    prompt = f"""Summarize the following text in {max_words} words or fewer. 
Keep the most important information about what was done, tools used, and outcomes.
Preserve key technical details like file names, function names, and specific actions taken.
Output ONLY the summary, no preamble or explanation.

Text to summarize:
{text}"""
    
    # Build the SQL query
    sql = f"""SELECT SNOWFLAKE.CORTEX.COMPLETE(
        'mistral-large2',
        '{prompt.replace("'", "''")}'
    ) as summary"""
    
    try:
        # Use snowsql or snowflake connector
        cmd = ['snow', 'sql', '-q', sql, '--format', 'json']
        if connection:
            cmd.extend(['-c', connection])
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            output = json.loads(result.stdout)
            if output and len(output) > 0:
                summary = output[0].get('SUMMARY', '').strip()
                if summary:
                    return summary
    except subprocess.TimeoutExpired:
        print("Warning: Cortex summarization timed out, using original text")
    except Exception as e:
        print(f"Warning: Cortex summarization failed ({e}), using original text")
    
    # Fallback: simple truncation if Cortex fails
    words = text.split()
    if len(words) > max_words:
        return ' '.join(words[:max_words]) + '...'
    return text


def iterative_summarize(text: str, max_words: int = 200, max_iterations: int = 3, connection: str = None) -> str:
    """
    Iteratively summarize text using Cortex until it's under max_words.
    
    Args:
        text: The text to summarize
        max_words: Maximum number of words allowed
        max_iterations: Maximum number of summarization attempts
        connection: Snowflake connection name
    
    Returns:
        Text summarized to <= max_words
    """
    current_text = text
    
    for i in range(max_iterations):
        word_count = len(current_text.split())
        
        if word_count <= max_words:
            return current_text
        
        # Be more aggressive each iteration
        reduction_factor = 0.5 if i > 0 else 0.6  # 50% reduction after first pass
        target_words = min(max_words - 10, int(word_count * reduction_factor))  # Aim below max
        
        print(f"  Summarizing: {word_count} words -> targeting {target_words} words (iteration {i+1})")
        current_text = summarize_with_cortex(current_text, target_words, connection)
    
    # Final check - if still over, do one more aggressive summarization targeting 80% of max
    final_count = len(current_text.split())
    if final_count > max_words:
        print(f"  Final pass: {final_count} words -> targeting {int(max_words * 0.8)} words")
        current_text = summarize_with_cortex(current_text, int(max_words * 0.8), connection)
    
    return current_text


def build_session_summary(session: dict, min_length: int = 100, max_words: int = 200, connection: str = None) -> str:
    """
    Build a meaningful summary for a session.
    
    If an AI-generated summary exists and meets min_length, use it.
    Otherwise, construct a summary from available session data.
    Always ensures the output is at least min_length characters.
    Limits output to max_words words.
    """
    # Check if AI-generated summary exists and is long enough
    ai_summary = session.get('summary', '')
    if ai_summary and len(ai_summary) >= min_length:
        # Use iterative summarization if over max_words
        if len(ai_summary.split()) > max_words:
            return iterative_summarize(ai_summary, max_words, connection=connection)
        return ai_summary
    
    # Build summary from session data
    parts = []
    
    # Add title context
    title = session.get('title', 'Untitled')
    parts.append(f"Task: {title}")
    
    # Add project info
    project = session.get('project', 'N/A')
    if project and project != 'N/A':
        working_dir = session.get('working_directory', '')
        parts.append(f"Project: {project} ({working_dir})")
    
    # Add user requests (what was asked)
    user_requests = session.get('user_requests', [])
    if user_requests:
        parts.append("User requests:")
        for i, req in enumerate(user_requests[:3], 1):  # First 3 requests
            # Clean up the request text
            clean_req = req.strip()[:200]
            if len(req) > 200:
                clean_req += "..."
            parts.append(f"  {i}. {clean_req}")
    
    # Add tools/actions taken
    tools_used = session.get('tools_used', [])
    if tools_used:
        parts.append(f"Tools used: {', '.join(tools_used)}")
    
    # Add code changes info
    lines_added = session.get('lines_added', 0)
    lines_removed = session.get('lines_removed', 0)
    if lines_added > 0 or lines_removed > 0:
        parts.append(f"Code changes: +{lines_added}/-{lines_removed} lines")
    
    # Add exchange count for context
    exchanges = session.get('exchanges', 0)
    parts.append(f"Conversation: {exchanges} exchanges")
    
    constructed_summary = '\n'.join(parts)
    
    # If constructed summary is still too short, combine with AI summary if available
    if len(constructed_summary) < min_length:
        if ai_summary:
            # Prepend the short AI summary to the constructed one
            constructed_summary = f"{ai_summary}\n\n{constructed_summary}"
        
        # If still too short, add more context
        if len(constructed_summary) < min_length:
            # Add connection info if available
            conn_name = session.get('connection_name')
            if conn_name:
                constructed_summary += f"\nConnection: {conn_name}"
            
            # Add session timing info
            created = session.get('created_at')
            updated = session.get('last_updated')
            if created:
                constructed_summary += f"\nCreated: {created}"
            if updated:
                constructed_summary += f"\nLast updated: {updated}"
            
            # Add file size for context
            file_size = session.get('file_size', 0)
            if file_size:
                constructed_summary += f"\nSession file size: {file_size:,} bytes"
    
    # Use iterative summarization if over max_words
    if len(constructed_summary.split()) > max_words:
        return iterative_summarize(constructed_summary, max_words, connection=connection)
    
    return constructed_summary


def summarize_daily(sessions_by_date: dict[str, list[dict]], min_summary_length: int = 100, 
                    max_words: int = 200, connection: str = None) -> list[dict]:
    """Create daily summaries from grouped sessions."""
    daily_summaries = []
    
    for date, sessions in sorted(sessions_by_date.items()):
        summary = {
            'date': date,
            'session_count': len(sessions),
            'total_exchanges': sum(s['exchanges'] for s in sessions),
            'total_tool_calls': sum(s['tool_calls'] for s in sessions),
            'total_lines_added': sum(s['lines_added'] for s in sessions),
            'total_lines_removed': sum(s['lines_removed'] for s in sessions),
            'projects': list(set(s['project'] for s in sessions if s['project'] != 'N/A')),
            'tools_used': list(set(tool for s in sessions for tool in s['tools_used'])),
            'sessions': []
        }
        
        for s in sessions:
            # Build a meaningful summary (AI-generated or constructed)
            print(f"Processing: {s['title'][:50]}...")
            session_summary = build_session_summary(
                s, 
                min_length=min_summary_length, 
                max_words=max_words,
                connection=connection
            )
            
            summary['sessions'].append({
                'title': s['title'],
                'project': s['project'],
                'exchanges': s['exchanges'],
                'tool_calls': s['tool_calls'],
                'lines_changed': f"+{s['lines_added']}/-{s['lines_removed']}",
                'summary': session_summary
            })
        
        daily_summaries.append(summary)
    
    return daily_summaries


def print_daily_summary(daily_summaries: list[dict]):
    """Print formatted daily summaries."""
    print("=" * 70)
    print("CORTEX CLI DAILY SESSION SUMMARY")
    print("=" * 70)
    print()
    
    for day in daily_summaries:
        print(f"### {day['date']}")
        print(f"Sessions: {day['session_count']} | "
              f"Exchanges: {day['total_exchanges']} | "
              f"Tool Calls: {day['total_tool_calls']} | "
              f"Code: +{day['total_lines_added']}/-{day['total_lines_removed']} lines")
        print(f"Projects: {', '.join(day['projects']) if day['projects'] else 'N/A'}")
        print(f"Tools: {', '.join(day['tools_used']) if day['tools_used'] else 'N/A'}")
        print()
        print("Activities:")
        for s in day['sessions']:
            print(f"  - {s['title']}")
            if s['summary']:
                # Print summary with proper indentation
                for line in s['summary'].split('\n'):
                    print(f"      {line}")
        print()
        print("-" * 70)
        print()


def main():
    parser = argparse.ArgumentParser(description='Read and summarize Cortex CLI sessions')
    parser.add_argument('--days', type=int, default=7, help='Number of days to look back (default: 7)')
    parser.add_argument('--since', type=str, help='Start date in YYYY-MM-DD format')
    parser.add_argument('--json', action='store_true', help='Output as JSON')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show detailed session info')
    args = parser.parse_args()
    
    since = None
    if args.since:
        since = datetime.strptime(args.since, '%Y-%m-%d')
    
    sessions = get_sessions(since=since, days=args.days)
    
    if not sessions:
        print("No sessions found for the specified period.")
        return
    
    sessions_by_date = group_by_date(sessions)
    daily_summaries = summarize_daily(sessions_by_date)
    
    if args.json:
        # Convert datetime objects to strings for JSON serialization
        output = []
        for day in daily_summaries:
            output.append(day)
        print(json.dumps(output, indent=2, default=str))
    else:
        print_daily_summary(daily_summaries)
        
        if args.verbose:
            print("\n" + "=" * 70)
            print("DETAILED SESSION LIST")
            print("=" * 70)
            for s in sessions:
                print(f"\nSession: {s['session_id']}")
                print(f"  Title: {s['title']}")
                print(f"  Modified: {s['modified_str']}")
                print(f"  Project: {s['project']}")
                print(f"  Exchanges: {s['exchanges']}")
                print(f"  Tools: {', '.join(s['tools_used']) if s['tools_used'] else 'N/A'}")


if __name__ == '__main__':
    main()
