"""
Reporter Module
---------------
Generates structured heal reports in:
  - Terminal output (Rich-formatted)
  - JSON file
  - HTML file (enterprise-ready)
"""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class HealRecord:
    """Record of a single healing operation."""
    test_name: str
    test_file: str
    broken_selector: str
    healed_selector: str
    heal_attempts: int
    healed: bool
    confidence: str          # "high" | "medium" | "low"
    error_type: str
    error_message: str
    diff_lines: list[str] = field(default_factory=list)
    llm_reasoning: str = ""
    duration_seconds: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class HealReport:
    """Full report for a healing session."""
    session_id: str
    started_at: str
    completed_at: str
    test_file: str
    total_failures: int
    healed_count: int
    failed_to_heal: int
    records: list[HealRecord] = field(default_factory=list)
    app_version: str = "v2"
    agent_version: str = "1.0.0"


def create_report(
    session_id: str,
    test_file: str,
    records: list[HealRecord],
    started_at: str,
) -> HealReport:
    """Create a HealReport from collected records."""
    healed = sum(1 for r in records if r.healed)
    failed = sum(1 for r in records if not r.healed)

    return HealReport(
        session_id=session_id,
        started_at=started_at,
        completed_at=datetime.now().isoformat(),
        test_file=test_file,
        total_failures=len(records),
        healed_count=healed,
        failed_to_heal=failed,
        records=records,
    )


def save_json_report(report: HealReport, output_dir: str = "./reports") -> str:
    """Save report as JSON. Returns path."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"heal_report_{report.session_id}.json"
    path = os.path.join(output_dir, filename)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(report), f, indent=2)

    return path


def save_html_report(report: HealReport, output_dir: str = "./reports") -> str:
    """Save enterprise-ready HTML report. Returns path."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"heal_report_{report.session_id}.html"
    path = os.path.join(output_dir, filename)

    html = _render_html(report)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)

    return path


def print_terminal_report(report: HealReport) -> None:
    """Print a Rich-formatted terminal report."""
    try:
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich import box
        console = Console()
        _print_rich(console, report)
    except ImportError:
        _print_plain(report)


def _print_rich(console, report: HealReport) -> None:
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    from rich.text import Text

    # Header
    status_color = "green" if report.failed_to_heal == 0 else "yellow"
    console.print()
    console.print(Panel(
        f"[bold]Self-Healing Agent Report[/bold]\n"
        f"Session: {report.session_id}\n"
        f"Test File: {os.path.basename(report.test_file)}\n"
        f"Started: {report.started_at[:19]}",
        style="blue"
    ))

    # Summary
    console.print()
    table = Table(box=box.ROUNDED, show_header=True, header_style="bold white on blue")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")

    table.add_row("Total Failures Detected", str(report.total_failures))
    table.add_row(
        "Successfully Healed",
        f"[green]{report.healed_count}[/green]"
    )
    table.add_row(
        "Failed to Heal",
        f"[red]{report.failed_to_heal}[/red]" if report.failed_to_heal > 0 else "[green]0[/green]"
    )
    heal_rate = (report.healed_count / report.total_failures * 100) if report.total_failures > 0 else 0
    table.add_row("Heal Rate", f"[{status_color}]{heal_rate:.0f}%[/{status_color}]")
    console.print(table)

    # Per-test details
    console.print()
    console.print("[bold]Test Healing Details:[/bold]")
    console.print()

    for rec in report.records:
        icon = "[green]HEALED[/green]" if rec.healed else "[red]FAILED[/red]"
        console.print(f"  {icon} {rec.test_name}")
        console.print(f"         Broken:  [red]{rec.broken_selector}[/red]")
        if rec.healed:
            console.print(f"         Healed:  [green]{rec.healed_selector}[/green]")
            console.print(f"         Confidence: {rec.confidence} | Attempts: {rec.heal_attempts}")
        else:
            console.print(f"         [dim]Could not find replacement after {rec.heal_attempts} attempt(s)[/dim]")
        console.print()

    console.print(f"[dim]Reports saved to ./reports/[/dim]")
    console.print()


def _print_plain(report: HealReport) -> None:
    """Fallback plain text report (no Rich)."""
    print("\n" + "="*60)
    print("SELF-HEALING AGENT REPORT")
    print("="*60)
    print(f"Session:  {report.session_id}")
    print(f"File:     {report.test_file}")
    print(f"Healed:   {report.healed_count}/{report.total_failures}")
    print()
    for rec in report.records:
        status = "HEALED" if rec.healed else "FAILED"
        print(f"  [{status}] {rec.test_name}")
        print(f"    Broken:  {rec.broken_selector}")
        print(f"    Healed:  {rec.healed_selector}")
        print()
    print("="*60)


def _render_html(report: HealReport) -> str:
    """Render the HTML report."""
    heal_rate = (report.healed_count / report.total_failures * 100) if report.total_failures > 0 else 0
    status_color = "#27ae60" if report.failed_to_heal == 0 else "#f39c12"

    records_html = ""
    for rec in report.records:
        status_class = "healed" if rec.healed else "failed"
        status_label = "HEALED" if rec.healed else "FAILED"
        diff_html = ""
        if rec.diff_lines:
            diff_html = "<pre class='diff'>" + "\n".join(rec.diff_lines) + "</pre>"

        records_html += f"""
        <div class="record {status_class}">
          <div class="record-header">
            <span class="badge badge-{status_class}">{status_label}</span>
            <span class="test-name">{rec.test_name}</span>
            <span class="confidence">{rec.confidence} confidence</span>
          </div>
          <div class="record-body">
            <div class="selector-row">
              <div class="selector broken">
                <label>Broken Selector</label>
                <code>{rec.broken_selector}</code>
              </div>
              <div class="arrow">&#8594;</div>
              <div class="selector healed-sel">
                <label>Healed Selector</label>
                <code>{rec.healed_selector if rec.healed else "N/A"}</code>
              </div>
            </div>
            <div class="meta">
              <span>Error: {rec.error_type}</span>
              <span>Attempts: {rec.heal_attempts}</span>
              <span>Duration: {rec.duration_seconds:.1f}s</span>
            </div>
            {f'<div class="reasoning"><strong>AI Reasoning:</strong> {rec.llm_reasoning[:300]}</div>' if rec.llm_reasoning else ''}
            {diff_html}
          </div>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Self-Healing Agent Report - {report.session_id}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Segoe UI', sans-serif; background: #f4f6f9; color: #333; }}
    .header {{ background: linear-gradient(135deg, #1a1a2e, #16213e); color: white; padding: 30px 40px; }}
    .header h1 {{ font-size: 24px; margin-bottom: 6px; }}
    .header p {{ color: #aaa; font-size: 13px; }}
    .container {{ max-width: 1000px; margin: 30px auto; padding: 0 20px; }}
    .summary {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 30px; }}
    .stat {{ background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); text-align: center; }}
    .stat .value {{ font-size: 32px; font-weight: 700; color: {status_color}; }}
    .stat .label {{ font-size: 12px; color: #888; margin-top: 4px; text-transform: uppercase; }}
    .record {{ background: white; border-radius: 10px; margin-bottom: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); overflow: hidden; }}
    .record.healed {{ border-left: 4px solid #27ae60; }}
    .record.failed {{ border-left: 4px solid #e74c3c; }}
    .record-header {{ display: flex; align-items: center; gap: 12px; padding: 16px 20px; background: #fafafa; border-bottom: 1px solid #eee; }}
    .test-name {{ font-weight: 600; font-size: 14px; flex: 1; }}
    .confidence {{ font-size: 12px; color: #888; }}
    .badge {{ padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 700; }}
    .badge-healed {{ background: #e8f5e9; color: #2e7d32; }}
    .badge-failed {{ background: #ffebee; color: #c62828; }}
    .record-body {{ padding: 20px; }}
    .selector-row {{ display: flex; align-items: center; gap: 16px; margin-bottom: 14px; }}
    .selector {{ flex: 1; }}
    .selector label {{ font-size: 11px; color: #888; text-transform: uppercase; display: block; margin-bottom: 4px; }}
    .selector code {{ background: #f4f6f9; padding: 6px 10px; border-radius: 6px; font-size: 13px; display: block; }}
    .selector.broken code {{ background: #fff0f0; color: #c62828; }}
    .selector.healed-sel code {{ background: #e8f5e9; color: #2e7d32; }}
    .arrow {{ font-size: 20px; color: #888; }}
    .meta {{ display: flex; gap: 16px; font-size: 12px; color: #888; margin-bottom: 10px; }}
    .reasoning {{ background: #f8f9fa; border-left: 3px solid #2e86ab; padding: 10px 14px; font-size: 13px; border-radius: 0 6px 6px 0; margin-top: 10px; }}
    .diff {{ background: #1e1e1e; color: #d4d4d4; padding: 12px 16px; border-radius: 8px; font-size: 12px; margin-top: 10px; overflow-x: auto; white-space: pre; }}
    .footer {{ text-align: center; padding: 30px; color: #aaa; font-size: 12px; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>Self-Healing Test Agent Report</h1>
    <p>Session: {report.session_id} &nbsp;|&nbsp; {report.started_at[:19]} &nbsp;|&nbsp; Agent v{report.agent_version}</p>
  </div>
  <div class="container">
    <div class="summary">
      <div class="stat"><div class="value">{report.total_failures}</div><div class="label">Failures Detected</div></div>
      <div class="stat"><div class="value" style="color:#27ae60">{report.healed_count}</div><div class="label">Healed</div></div>
      <div class="stat"><div class="value" style="color:#e74c3c">{report.failed_to_heal}</div><div class="label">Not Healed</div></div>
      <div class="stat"><div class="value" style="color:{status_color}">{heal_rate:.0f}%</div><div class="label">Heal Rate</div></div>
    </div>
    <h2 style="margin-bottom:16px;color:#1a1a2e;">Test Results</h2>
    {records_html}
  </div>
  <div class="footer">Generated by Self-Healing Test Automation Agent &copy; 2026</div>
</body>
</html>"""
