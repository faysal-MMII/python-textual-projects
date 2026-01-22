from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Header, Footer, Static, Tree, DataTable, Input, Button, Label
from textual.reactive import reactive
from textual.binding import Binding
import git
from pathlib import Path
from datetime import datetime

class GitViewer(App):
    """A Git Repository Viewer TUI"""
    
    CSS = """
    Screen {
        background: $surface;
    }
    
    #header-container {
        background: $primary;
        color: $text;
        height: 3;
        padding: 1;
    }
    
    #main-container {
        height: 1fr;
        layout: horizontal;
    }
    
    #left-panel {
        width: 40%;
        border: solid $primary;
        padding: 1;
    }
    
    #right-panel {
        width: 60%;
        border: solid $primary;
        padding: 1;
    }
    
    #info-label {
        color: $success;
        margin-bottom: 1;
    }
    
    #error-label {
        color: $error;
        margin-bottom: 1;
    }
    
    DataTable {
        height: 1fr;
    }
    
    Tree {
        height: 1fr;
    }
    
    Button {
        margin: 1;
    }
    
    Input {
        margin-bottom: 1;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("c", "show_commits", "Commits"),
        Binding("b", "show_branches", "Branches"),
        Binding("f", "show_files", "Files"),
    ]
    
    repo_path = reactive("")
    current_view = reactive("commits")
    
    def __init__(self):
        super().__init__()
        self.repo = None
        self.selected_commit = None
    
    def compose(self) -> ComposeResult:
        """Create child widgets"""
        yield Header()
        
        with Container(id="header-container"):
            yield Label("🔍 Git Repository Viewer", id="title-label")
            yield Label("", id="info-label")
            yield Label("", id="error-label")
        
        with Container(id="main-container"):
            with Vertical(id="left-panel"):
                yield Input(placeholder="Enter repository path...", id="repo-input")
                yield Button("Open Repository", id="open-button", variant="primary")
                yield Label("Repository Info:", id="panel-title")
                yield Static("No repository loaded", id="repo-info")
            
            with Vertical(id="right-panel"):
                yield Label("Commits:", id="content-title")
                yield DataTable(id="content-table")
        
        yield Footer()
    
    def on_mount(self) -> None:
        """Set up the table when app starts"""
        table = self.query_one("#content-table", DataTable)
        table.cursor_type = "row"
        
        # Try to open current directory
        try:
            current_path = Path.cwd()
            if (current_path / ".git").exists():
                self.load_repository(str(current_path))
                self.query_one("#repo-input", Input).value = str(current_path)
        except:
            pass
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press"""
        if event.button.id == "open-button":
            repo_path = self.query_one("#repo-input", Input).value
            if repo_path:
                self.load_repository(repo_path)
    
    def load_repository(self, path: str) -> None:
        """Load a git repository"""
        try:
            self.repo = git.Repo(path)
            self.repo_path = path
            
            # Update info label
            info_label = self.query_one("#info-label", Label)
            info_label.update(f"✓ Repository loaded: {path}")
            
            # Clear error
            error_label = self.query_one("#error-label", Label)
            error_label.update("")
            
            # Update repository info
            self.update_repo_info()
            
            # Show commits by default
            self.show_commits_view()
            
        except git.InvalidGitRepositoryError:
            error_label = self.query_one("#error-label", Label)
            error_label.update(f"✗ Not a valid git repository: {path}")
        except Exception as e:
            error_label = self.query_one("#error-label", Label)
            error_label.update(f"✗ Error: {str(e)}")
    
    def update_repo_info(self) -> None:
        """Update repository information panel"""
        if not self.repo:
            return
        
        try:
            # Get repository info
            branch = self.repo.active_branch.name
            commits = list(self.repo.iter_commits())[:10]
            commit_count = len(commits)
            branches = list(self.repo.branches)
            branch_count = len(branches)
            
            # Get remote info
            remotes = list(self.repo.remotes)
            remote_info = ""
            if remotes:
                remote_info = f"\n• Remote: {remotes[0].name} ({remotes[0].url})"
            
            info_text = f"""
- Current Branch: {branch}
- Total Commits (recent): {commit_count}+
- Total Branches: {branch_count}{remote_info}
- Working Directory: {'Clean' if not self.repo.is_dirty() else 'Modified'}
            """
            
            repo_info = self.query_one("#repo-info", Static)
            repo_info.update(info_text)
            
        except Exception as e:
            repo_info = self.query_one("#repo-info", Static)
            repo_info.update(f"Error getting repo info: {str(e)}")
    
    def show_commits_view(self) -> None:
        """Show commits in the table"""
        if not self.repo:
            return
        
        self.current_view = "commits"
        
        # Update title
        content_title = self.query_one("#content-title", Label)
        content_title.update("📝 Commit History (Last 50):")
        
        # Set up table
        table = self.query_one("#content-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Hash", "Author", "Date", "Message")
        
        try:
            # Get last 50 commits
            commits = list(self.repo.iter_commits(max_count=50))
            
            for commit in commits:
                # Format date
                commit_date = datetime.fromtimestamp(commit.committed_date)
                date_str = commit_date.strftime("%Y-%m-%d %H:%M")
                
                # Truncate message
                message = commit.message.split('\n')[0][:50]
                
                # Add row
                table.add_row(
                    commit.hexsha[:8],
                    commit.author.name[:20],
                    date_str,
                    message
                )
        except Exception as e:
            table.add_row("Error", str(e), "", "")
    
    def show_branches_view(self) -> None:
        """Show branches in the table"""
        if not self.repo:
            return
        
        self.current_view = "branches"
        
        # Update title
        content_title = self.query_one("#content-title", Label)
        content_title.update("🌿 Branches:")
        
        # Set up table
        table = self.query_one("#content-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Branch", "Last Commit", "Author", "Date")
        
        try:
            branches = list(self.repo.branches)
            
            for branch in branches:
                # Get last commit on this branch
                commit = branch.commit
                commit_date = datetime.fromtimestamp(commit.committed_date)
                date_str = commit_date.strftime("%Y-%m-%d %H:%M")
                
                # Mark active branch
                branch_name = branch.name
                if branch == self.repo.active_branch:
                    branch_name = f"* {branch_name}"
                
                table.add_row(
                    branch_name,
                    commit.hexsha[:8],
                    commit.author.name[:20],
                    date_str
                )
        except Exception as e:
            table.add_row("Error", str(e), "", "")
    
    def show_files_view(self) -> None:
        """Show files in the repository"""
        if not self.repo:
            return
        
        self.current_view = "files"
        
        # Update title
        content_title = self.query_one("#content-title", Label)
        content_title.update("📁 Files in Repository:")
        
        # Set up table
        table = self.query_one("#content-table", DataTable)
        table.clear(columns=True)
        table.add_columns("File", "Status", "Size", "Last Modified")
        
        try:
            # Get all tracked files
            tracked_files = self.repo.git.ls_files().split('\n')
            
            for file_path in tracked_files[:100]:  # Limit to 100 files
                if not file_path:
                    continue
                
                full_path = Path(self.repo.working_dir) / file_path
                
                if full_path.exists():
                    # Get file info
                    size = full_path.stat().st_size
                    size_str = self.format_size(size)
                    
                    # Get last modified
                    mtime = full_path.stat().st_mtime
                    modified_date = datetime.fromtimestamp(mtime)
                    modified_str = modified_date.strftime("%Y-%m-%d %H:%M")
                    
                    # Check if modified
                    status = "Clean"
                    if file_path in self.repo.untracked_files:
                        status = "Untracked"
                    elif self.repo.is_dirty(path=file_path):
                        status = "Modified"
                    
                    table.add_row(
                        file_path,
                        status,
                        size_str,
                        modified_str
                    )
        except Exception as e:
            table.add_row("Error", str(e), "", "")
    
    def format_size(self, size: int) -> str:
        """Format file size"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    def action_refresh(self) -> None:
        """Refresh current view"""
        if not self.repo:
            return
        
        if self.current_view == "commits":
            self.show_commits_view()
        elif self.current_view == "branches":
            self.show_branches_view()
        elif self.current_view == "files":
            self.show_files_view()
        
        self.update_repo_info()
    
    def action_show_commits(self) -> None:
        """Show commits view"""
        self.show_commits_view()
    
    def action_show_branches(self) -> None:
        """Show branches view"""
        self.show_branches_view()
    
    def action_show_files(self) -> None:
        """Show files view"""
        self.show_files_view()

if __name__ == "__main__":
    app = GitViewer()
    app.run()