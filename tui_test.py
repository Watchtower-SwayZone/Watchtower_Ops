from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, DataTable, Log
from textual.containers import Horizontal, Vertical

class WatchtowerDashboard(App):
    """A visual Terminal User Interface (TUI) for the Command Center."""
    
    CSS = """
    Screen {
        background: #111111;
    }
    #sidebar {
        width: 30%;
        border-right: solid green;
    }
    #main_view {
        width: 70%;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="sidebar"):
                yield Static("🛡️ WATCHTOWER TARGETS\n\n- karenkaki\n- torvalds\n- space_monkey", classes="panel")
            with Vertical(id="main_view"):
                yield DataTable()
                yield Log(id="syslog")
        yield Footer()

    def on_mount(self) -> None:
        # Populate the Data Table
        table = self.query_one(DataTable)
        table.add_columns("Platform", "Status", "Payload Size")
        table.add_rows([
            ("GitHub", "EXTRACTED", "1529 bytes"),
            ("Discord", "EXTRACTED", "1422 bytes"),
            ("Twitter", "FAILED", "0 bytes")
        ])
        
        # Write to the live system log
        log = self.query_one(Log)
        log.write_line("[SYSTEM] Watchtower TUI Initialized.")
        log.write_line("[SYSTEM] OptiPlex Memory Stable. Zero browser overhead detected.")

if __name__ == "__main__":
    app = WatchtowerDashboard()
    app.run()
