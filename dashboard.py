# TARGET ENVIRONMENT: Python virtual environment (Host OS: OptiPlex)
import asyncio
import sys
from datetime import datetime

# Dependency check to prevent silent failures
try:
    from rich.console import Console
    from rich.layout import Layout
    from rich.live import Live
    from rich.panel import Panel
    from rich.table import Table
except ImportError:
    print("[-] FATAL: 'rich' library not found. Run: pip install rich")
    sys.exit(1)

console = Console()

def generate_layout() -> Layout:
    """Constructs the TUI dashboard grid."""
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main", ratio=1),
        Layout(name="footer", size=3)
    )
    layout["main"].split_row(
        Layout(name="mesh_status", ratio=1),
        Layout(name="tasks", ratio=2)
    )
    return layout

def update_dashboard(layout: Layout) -> None:
    """Injects live data into the panels."""
    time_str = datetime.now().strftime("%H:%M:%S")
    layout["header"].update(
        Panel(f"[bold cyan]WATCHTOWER COMMAND CENTER[/] | Local Time: [yellow]{time_str}[/]", style="bold blue")
    )
    
    # Mesh Topology Panel
    mesh_table = Table.grid(expand=True)
    mesh_table.add_column("Node", style="cyan", justify="left")
    mesh_table.add_column("IP", style="magenta", justify="center")
    mesh_table.add_column("Status", style="green", justify="right")
    
    mesh_table.add_row("OptiPlex Base", "192.168.68.110", "[bold green]ONLINE[/]")
    mesh_table.add_row("Deco Mesh GW", "192.168.68.1", "[bold green]ONLINE[/]")
    mesh_table.add_row("S25 Edge", "192.168.68.109", "[bold green]SYNCED[/]")
    mesh_table.add_row("Tab A8", "192.168.68.52", "[bold red]OFFLINE[/]")
    layout["mesh_status"].update(Panel(mesh_table, title="Mesh Topology", border_style="green"))

    # Operations Panel
    task_table = Table("Task ID", "Target", "Status", expand=True)
    task_table.add_row("SYS-01", "TUI Render", "[bold green]ACTIVE[/]")
    task_table.add_row("OSINT-01", "Shodan Monitor", "[yellow]STANDBY[/]")
    layout["tasks"].update(Panel(task_table, title="Active Tasks", border_style="red"))
    
    layout["footer"].update(Panel("Mem: Stable | Recon Ops: STANDBY | Ctrl+C to Exit", style="dim"))

async def run_dashboard() -> None:
    """Main async event loop."""
    layout = generate_layout()
    with Live(layout, refresh_per_second=4, screen=True):
        while True:
            update_dashboard(layout)
            await asyncio.sleep(1)

if __name__ == "__main__":
    try:
        asyncio.run(run_dashboard())
    except KeyboardInterrupt:
        console.print("\n[red][!] Dashboard terminated by Operator.[/]")