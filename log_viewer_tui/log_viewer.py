from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Header, Footer, Static, Label, Input, Button, RichLog
from textual.binding import Binding
from pathlib import Path
import time
import re

class LogViewer(App):
    """Log File Viewer TUI Application"""
    
    CSS = """
    Screen {
        background: $surface;
    }
    
    #header-container {
        background: $primary;
        height: 5;
        padding: 1;
    }
    
    #controls {
        background: $panel;
        height: 7;
        padding: 1;
    }
    
    #log-container {
        height: 1fr;
        border: solid $primary;
        padding: 1;
    }
    
    #stats-container {
        background: $panel;
        height: 4;
        padding: 1;
        layout: horizontal;
    }
    
    Input {
        margin: 1;
    }
    
    Button {
        margin: 1;
    }
    
    RichLog {
        height: 1fr;
        border: solid $accent;
    }
    
    .stat-box {
        width: 1fr;
        padding: 0 2;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("c", "clear", "Clear"),
        Binding("f", "follow", "Follow"),
        Binding("e", "filter_error", "Errors Only"),
        Binding("w", "filter_warning", "Warnings"),
        Binding("a", "filter_all", "Show All"),
    ]
    
    def __init__(self):
        super().__init__()
        self.log_file = None
        self.file_size = 0
        self.following = False
        self.filter_level = "ALL"
        self.search_term = ""
        
        # Stats
        self.total_lines = 0
        self.error_count = 0
        self.warning_count = 0
        self.info_count = 0
    
    def compose(self) -> ComposeResult:
        """Create child widgets"""
        yield Header()
        
        with Container(id="header-container"):
            yield Label("📋 Log File Viewer", id="title")
            yield Label("No file loaded", id="file-info")
        
        with Horizontal(id="controls"):
            yield Input(placeholder="Enter log file path...", id="file-input")
            yield Button("Open", id="open-button", variant="primary")
            yield Button("Follow", id="follow-button", variant="default")
            yield Input(placeholder="Search...", id="search-input")
        
        with Container(id="log-container"):
            yield RichLog(id="log-display", wrap=False, highlight=True, markup=True)
        
        with Horizontal(id="stats-container"):
            with Static(classes="stat-box"):
                yield Label("📊 Statistics", id="stats-title")
            with Static(classes="stat-box"):
                yield Label("Total: 0", id="stat-total")
            with Static(classes="stat-box"):
                yield Label("Errors: 0", id="stat-errors")
            with Static(classes="stat-box"):
                yield Label("Warnings: 0", id="stat-warnings")
            with Static(classes="stat-box"):
                yield Label("Filter: ALL", id="stat-filter")
        
        yield Footer()
    
    def on_mount(self) -> None:
        """Initialize on mount"""
        # Try to load sample.log if it exists
        sample_log = Path("sample.log")
        if sample_log.exists():
            self.load_log_file(str(sample_log))
            self.query_one("#file-input", Input).value = str(sample_log)
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses"""
        if event.button.id == "open-button":
            file_path = self.query_one("#file-input", Input).value
            if file_path:
                self.load_log_file(file_path)
        elif event.button.id == "follow-button":
            self.action_follow()
    
    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle search input changes"""
        if event.input.id == "search-input":
            self.search_term = event.value
            self.refresh_display()
    
    def load_log_file(self, file_path: str) -> None:
        """Load a log file"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                self.show_error(f"File not found: {file_path}")
                return
            
            self.log_file = path
            self.file_size = path.stat().st_size
            
            # Update file info
            file_info = self.query_one("#file-info", Label)
            file_info.update(f"📁 {path.name} ({self.format_size(self.file_size)})")
            
            # Load and display file
            self.refresh_display()
            
        except Exception as e:
            self.show_error(f"Error loading file: {str(e)}")
    
    def refresh_display(self) -> None:
        """Refresh the log display"""
        if not self.log_file:
            return
        
        try:
            log_display = self.query_one("#log-display", RichLog)
            log_display.clear()
            
            # Reset stats
            self.total_lines = 0
            self.error_count = 0
            self.warning_count = 0
            self.info_count = 0
            
            # Read file
            with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            # Process and display lines
            for line in lines[-1000:]:  # Show last 1000 lines
                line = line.rstrip()
                if not line:
                    continue
                
                self.total_lines += 1
                
                # Determine log level
                level = self.detect_log_level(line)
                
                # Count by level
                if level == "ERROR" or level == "CRITICAL":
                    self.error_count += 1
                elif level == "WARNING":
                    self.warning_count += 1
                elif level == "INFO" or level == "DEBUG":
                    self.info_count += 1
                
                # Apply filter
                if self.filter_level != "ALL":
                    if self.filter_level == "ERROR" and level not in ["ERROR", "CRITICAL"]:
                        continue
                    elif self.filter_level == "WARNING" and level != "WARNING":
                        continue
                
                # Apply search filter
                if self.search_term and self.search_term.lower() not in line.lower():
                    continue
                
                # Format and display
                formatted_line = self.format_log_line(line, level)
                log_display.write(formatted_line)
            
            # Update stats
            self.update_stats()
            
        except Exception as e:
            self.show_error(f"Error reading file: {str(e)}")
    
    def detect_log_level(self, line: str) -> str:
        """Detect log level from line"""
        line_upper = line.upper()
        
        if "CRITICAL" in line_upper or "FATAL" in line_upper:
            return "CRITICAL"
        elif "ERROR" in line_upper:
            return "ERROR"
        elif "WARNING" in line_upper or "WARN" in line_upper:
            return "WARNING"
        elif "INFO" in line_upper:
            return "INFO"
        elif "DEBUG" in line_upper:
            return "DEBUG"
        else:
            return "INFO"
    
    def format_log_line(self, line: str, level: str) -> str:
        """Format log line with colors"""
        # Color by level
        if level == "CRITICAL":
            return f"[bold red on black]{line}[/]"
        elif level == "ERROR":
            return f"[bold red]{line}[/]"
        elif level == "WARNING":
            return f"[bold yellow]{line}[/]"
        elif level == "INFO":
            return f"[green]{line}[/]"
        elif level == "DEBUG":
            return f"[dim]{line}[/]"
        else:
            return line
    
    def update_stats(self) -> None:
        """Update statistics display"""
        self.query_one("#stat-total", Label).update(f"Total: {self.total_lines}")
        self.query_one("#stat-errors", Label).update(f"[red]Errors: {self.error_count}[/]")
        self.query_one("#stat-warnings", Label).update(f"[yellow]Warnings: {self.warning_count}[/]")
        self.query_one("#stat-filter", Label).update(f"Filter: {self.filter_level}")
    
    def show_error(self, message: str) -> None:
        """Show error message"""
        file_info = self.query_one("#file-info", Label)
        file_info.update(f"[red]✗ {message}[/]")
    
    def format_size(self, size: int) -> str:
        """Format file size"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    def action_refresh(self) -> None:
        """Refresh the display"""
        if self.log_file:
            self.refresh_display()
    
    def action_clear(self) -> None:
        """Clear the display"""
        log_display = self.query_one("#log-display", RichLog)
        log_display.clear()
    
    def action_follow(self) -> None:
        """Toggle follow mode"""
        self.following = not self.following
        
        button = self.query_one("#follow-button", Button)
        if self.following:
            button.variant = "success"
            button.label = "Following..."
            self.set_interval(1, self.follow_log)
        else:
            button.variant = "default"
            button.label = "Follow"
    
    def follow_log(self) -> None:
        """Follow log file (tail -f)"""
        if not self.following or not self.log_file:
            return
        
        try:
            current_size = self.log_file.stat().st_size
            
            if current_size > self.file_size:
                # File has grown, read new content
                with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
                    f.seek(self.file_size)
                    new_lines = f.readlines()
                
                log_display = self.query_one("#log-display", RichLog)
                
                for line in new_lines:
                    line = line.rstrip()
                    if line:
                        level = self.detect_log_level(line)
                        formatted_line = self.format_log_line(line, level)
                        log_display.write(formatted_line)
                        
                        # Update counts
                        self.total_lines += 1
                        if level in ["ERROR", "CRITICAL"]:
                            self.error_count += 1
                        elif level == "WARNING":
                            self.warning_count += 1
                
                self.file_size = current_size
                self.update_stats()
        except:
            pass
    
    def action_filter_error(self) -> None:
        """Filter to show only errors"""
        self.filter_level = "ERROR"
        self.refresh_display()
    
    def action_filter_warning(self) -> None:
        """Filter to show only warnings"""
        self.filter_level = "WARNING"
        self.refresh_display()
    
    def action_filter_all(self) -> None:
        """Show all log levels"""
        self.filter_level = "ALL"
        self.refresh_display()

if __name__ == "__main__":
    app = LogViewer()
    app.run()