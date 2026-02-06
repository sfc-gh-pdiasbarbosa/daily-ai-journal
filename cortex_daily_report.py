#!/usr/bin/env python3
"""
Cortex CLI Daily Report Generator

Generates a formatted daily summary report of Cortex CLI usage for a given date range.
Uses cortex_session_reader.py to read session data.

Usage:
    python cortex_daily_report.py 2026-01-28 2026-02-03           # Specific date range
    python cortex_daily_report.py 2026-01-28                      # Single day
    python cortex_daily_report.py --last-week                     # Last 7 days
    python cortex_daily_report.py --last-month                    # Last 30 days
    python cortex_daily_report.py 2026-01-28 2026-02-03 --format markdown
    python cortex_daily_report.py 2026-01-28 2026-02-03 --format json
    python cortex_daily_report.py 2026-01-28 2026-02-03 --output report.md
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Import from cortex_session_reader
from cortex_session_reader import get_sessions, group_by_date, summarize_daily


def format_markdown_report(daily_summaries: list[dict], start_date: str, end_date: str) -> str:
    """Generate a markdown formatted report."""
    lines = []
    
    # Header
    lines.append(f"# Cortex CLI Daily Usage Report")
    lines.append(f"**Period:** {start_date} to {end_date}")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    
    # Overall summary
    total_sessions = sum(d['session_count'] for d in daily_summaries)
    total_exchanges = sum(d['total_exchanges'] for d in daily_summaries)
    total_tool_calls = sum(d['total_tool_calls'] for d in daily_summaries)
    total_lines_added = sum(d['total_lines_added'] for d in daily_summaries)
    total_lines_removed = sum(d['total_lines_removed'] for d in daily_summaries)
    all_projects = set()
    all_tools = set()
    for d in daily_summaries:
        all_projects.update(d['projects'])
        all_tools.update(d['tools_used'])
    
    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Total |")
    lines.append("|--------|-------|")
    lines.append(f"| Days Active | {len(daily_summaries)} |")
    lines.append(f"| Sessions | {total_sessions} |")
    lines.append(f"| Exchanges | {total_exchanges} |")
    lines.append(f"| Tool Calls | {total_tool_calls} |")
    lines.append(f"| Lines Added | +{total_lines_added} |")
    lines.append(f"| Lines Removed | -{total_lines_removed} |")
    lines.append(f"| Projects | {len(all_projects)} |")
    lines.append("")
    
    if all_projects:
        lines.append(f"**Projects worked on:** {', '.join(sorted(all_projects))}")
        lines.append("")
    
    if all_tools:
        lines.append(f"**Tools used:** {', '.join(sorted(all_tools))}")
        lines.append("")
    
    # Daily breakdown
    lines.append("---")
    lines.append("")
    lines.append("## Daily Breakdown")
    lines.append("")
    
    for day in daily_summaries:
        lines.append(f"### {day['date']}")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Sessions | {day['session_count']} |")
        lines.append(f"| Exchanges | {day['total_exchanges']} |")
        lines.append(f"| Tool Calls | {day['total_tool_calls']} |")
        lines.append(f"| Code Changes | +{day['total_lines_added']} / -{day['total_lines_removed']} lines |")
        lines.append(f"| Projects | {', '.join(day['projects']) if day['projects'] else 'N/A'} |")
        lines.append(f"| Tools | {', '.join(day['tools_used']) if day['tools_used'] else 'N/A'} |")
        lines.append("")
        
        lines.append("**Activities:**")
        for s in day['sessions']:
            lines.append(f"- **{s['title']}**")
            if s['summary']:
                # Format summary with proper indentation
                lines.append("")
                lines.append("  ```")
                for line in s['summary'].split('\n'):
                    lines.append(f"  {line}")
                lines.append("  ```")
                lines.append("")
        lines.append("")
        lines.append("---")
        lines.append("")
    
    return '\n'.join(lines)


def format_text_report(daily_summaries: list[dict], start_date: str, end_date: str) -> str:
    """Generate a plain text formatted report."""
    lines = []
    
    lines.append("=" * 70)
    lines.append("CORTEX CLI DAILY USAGE REPORT")
    lines.append(f"Period: {start_date} to {end_date}")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 70)
    lines.append("")
    
    # Overall summary
    total_sessions = sum(d['session_count'] for d in daily_summaries)
    total_exchanges = sum(d['total_exchanges'] for d in daily_summaries)
    total_tool_calls = sum(d['total_tool_calls'] for d in daily_summaries)
    total_lines_added = sum(d['total_lines_added'] for d in daily_summaries)
    total_lines_removed = sum(d['total_lines_removed'] for d in daily_summaries)
    
    lines.append("SUMMARY")
    lines.append("-" * 70)
    lines.append(f"  Days Active:    {len(daily_summaries)}")
    lines.append(f"  Sessions:       {total_sessions}")
    lines.append(f"  Exchanges:      {total_exchanges}")
    lines.append(f"  Tool Calls:     {total_tool_calls}")
    lines.append(f"  Code Changes:   +{total_lines_added} / -{total_lines_removed} lines")
    lines.append("")
    
    # Daily breakdown
    lines.append("DAILY BREAKDOWN")
    lines.append("-" * 70)
    lines.append("")
    
    for day in daily_summaries:
        lines.append(f"### {day['date']}")
        lines.append(f"    Sessions: {day['session_count']} | "
                    f"Exchanges: {day['total_exchanges']} | "
                    f"Tool Calls: {day['total_tool_calls']} | "
                    f"Code: +{day['total_lines_added']}/-{day['total_lines_removed']}")
        lines.append(f"    Projects: {', '.join(day['projects']) if day['projects'] else 'N/A'}")
        lines.append(f"    Tools: {', '.join(day['tools_used']) if day['tools_used'] else 'N/A'}")
        lines.append("")
        lines.append("    Activities:")
        for s in day['sessions']:
            lines.append(f"      - {s['title']}")
            if s['summary']:
                # Print full summary with indentation
                for line in s['summary'].split('\n'):
                    lines.append(f"          {line}")
                lines.append("")
        lines.append("")
        lines.append("-" * 70)
        lines.append("")
    
    return '\n'.join(lines)


def format_json_report(daily_summaries: list[dict], start_date: str, end_date: str) -> str:
    """Generate a JSON formatted report."""
    total_sessions = sum(d['session_count'] for d in daily_summaries)
    total_exchanges = sum(d['total_exchanges'] for d in daily_summaries)
    total_tool_calls = sum(d['total_tool_calls'] for d in daily_summaries)
    total_lines_added = sum(d['total_lines_added'] for d in daily_summaries)
    total_lines_removed = sum(d['total_lines_removed'] for d in daily_summaries)
    
    all_projects = set()
    all_tools = set()
    for d in daily_summaries:
        all_projects.update(d['projects'])
        all_tools.update(d['tools_used'])
    
    report = {
        'report_metadata': {
            'start_date': start_date,
            'end_date': end_date,
            'generated_at': datetime.now().isoformat()
        },
        'summary': {
            'days_active': len(daily_summaries),
            'total_sessions': total_sessions,
            'total_exchanges': total_exchanges,
            'total_tool_calls': total_tool_calls,
            'total_lines_added': total_lines_added,
            'total_lines_removed': total_lines_removed,
            'projects': sorted(list(all_projects)),
            'tools_used': sorted(list(all_tools))
        },
        'daily_breakdown': daily_summaries
    }
    
    return json.dumps(report, indent=2, default=str)


def generate_report(start_date: datetime, end_date: datetime, output_format: str = 'text', 
                    connection: str = None) -> str:
    """Generate a daily usage report for the given date range."""
    
    # Get sessions within the date range
    sessions = get_sessions(since=start_date)
    
    # Filter to only include sessions within the end date
    end_of_day = end_date.replace(hour=23, minute=59, second=59)
    sessions = [s for s in sessions if s['modified'] <= end_of_day]
    
    if not sessions:
        return f"No sessions found between {start_date.strftime('%Y-%m-%d')} and {end_date.strftime('%Y-%m-%d')}"
    
    # Group and summarize
    sessions_by_date = group_by_date(sessions)
    daily_summaries = summarize_daily(sessions_by_date, connection=connection)
    
    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')
    
    if output_format == 'markdown':
        return format_markdown_report(daily_summaries, start_str, end_str)
    elif output_format == 'json':
        return format_json_report(daily_summaries, start_str, end_str)
    else:
        return format_text_report(daily_summaries, start_str, end_str)


def parse_date(date_str: str) -> datetime:
    """Parse a date string in YYYY-MM-DD format."""
    try:
        return datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_str}. Use YYYY-MM-DD")


def main():
    parser = argparse.ArgumentParser(
        description='Generate daily usage report for Cortex CLI sessions',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s 2026-01-28 2026-02-03           # Specific date range
  %(prog)s 2026-01-28                      # Single day
  %(prog)s --last-week                     # Last 7 days
  %(prog)s --last-month                    # Last 30 days
  %(prog)s 2026-01-28 2026-02-03 -f markdown
  %(prog)s 2026-01-28 2026-02-03 -o report.md
        """
    )
    
    parser.add_argument('start_date', nargs='?', type=parse_date,
                        help='Start date (YYYY-MM-DD)')
    parser.add_argument('end_date', nargs='?', type=parse_date,
                        help='End date (YYYY-MM-DD), defaults to start_date if not provided')
    
    parser.add_argument('--last-week', action='store_true',
                        help='Generate report for the last 7 days')
    parser.add_argument('--last-month', action='store_true',
                        help='Generate report for the last 30 days')
    
    parser.add_argument('-f', '--format', choices=['text', 'markdown', 'json'],
                        default='text', help='Output format (default: text)')
    parser.add_argument('-o', '--output', type=str,
                        help='Output file path (prints to stdout if not specified)')
    parser.add_argument('-c', '--connection', type=str,
                        help='Snowflake connection name for Cortex LLM summarization')
    
    args = parser.parse_args()
    
    # Determine date range
    if args.last_week:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
    elif args.last_month:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
    elif args.start_date:
        start_date = args.start_date
        end_date = args.end_date if args.end_date else args.start_date
    else:
        parser.error("Please provide a date range, or use --last-week or --last-month")
    
    # Ensure start_date <= end_date
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    
    # Generate report
    report = generate_report(start_date, end_date, args.format, connection=args.connection)
    
    # Output
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(report)
        print(f"Report saved to: {output_path}")
    else:
        print(report)


if __name__ == '__main__':
    main()
