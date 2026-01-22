from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Header, Footer, Static, Label, ProgressBar, RichLog
from textual.binding import Binding
import psutil
import time

class SystemMonitor(App):
    """System Monitor TUI Application"""
    
    CSS = """
    Screen {
        background: $surface;
    }
    
    #main-container {
        layout: grid;
        grid-size: 2;
        grid-gutter: 1;
        padding: 1;
    }
    
    .widget-box {
        border: solid $primary;
        padding: 1;
        height: 12;
    }
    
    .process-box {
        border: solid $primary;
        padding: 1;
        height: 20;
        column-span: 2;
    }
    
    Label {
        margin-bottom: 1;
    }
    
    ProgressBar {
        margin-bottom: 1;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
    ]
    
    def compose(self) -> ComposeResult:
        yield Header()
        
        with Container(id="main-container"):
            # CPU Widget
            with Static(classes="widget-box"):
                yield Label("💻 CPU Usage", id="cpu-title")
                yield ProgressBar(total=100, show_eta=False, id="cpu-progress")
                yield Label("Initializing...", id="cpu-label")
                yield Label("", id="cpu-detail")
            
            # Memory Widget
            with Static(classes="widget-box"):
                yield Label("🧠 Memory Usage", id="mem-title")
                yield ProgressBar(total=100, show_eta=False, id="mem-progress")
                yield Label("Initializing...", id="mem-label")
                yield Label("", id="mem-detail")
            
            # Disk Widget
            with Static(classes="widget-box"):
                yield Label("💾 Disk Usage", id="disk-title")
                yield ProgressBar(total=100, show_eta=False, id="disk-progress")
                yield Label("Initializing...", id="disk-label")
                yield Label("", id="disk-detail")
            
            # Network Widget
            with Static(classes="widget-box"):
                yield Label("🌐 Network", id="net-title")
                yield Label("Initializing...", id="net-sent")
                yield Label("Initializing...", id="net-recv")
                yield Label("", id="net-detail")
            
            # Process Widget
            with Static(classes="process-box"):
                yield Label("📊 Top Processes (by CPU)", id="process-title")
                yield RichLog(id="process-list", markup=True, wrap=False)
        
        yield Footer()
    
    def on_mount(self) -> None:
        """Initialize and start updates"""
        self.last_net = psutil.net_io_counters()
        self.last_time = time.time()
        
        # Update immediately
        self.update_all()
        
        # Set up intervals
        self.set_interval(1, self.update_all)
    
    def update_all(self) -> None:
        """Update all widgets"""
        self.update_cpu()
        self.update_memory()
        self.update_disk()
        self.update_network()
        self.update_processes()
    
    def update_cpu(self) -> None:
        """Update CPU widget"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_count = psutil.cpu_count()
            
            # Update progress bar
            progress = self.query_one("#cpu-progress", ProgressBar)
            progress.update(progress=cpu_percent)
            
            # Update labels
            label = self.query_one("#cpu-label", Label)
            label.update(f"[bold green]{cpu_percent:.1f}%[/]")
            
            detail = self.query_one("#cpu-detail", Label)
            detail.update(f"Cores: {cpu_count}")
        except Exception as e:
            pass
    
    def update_memory(self) -> None:
        """Update memory widget"""
        try:
            mem = psutil.virtual_memory()
            percent = mem.percent
            used_gb = mem.used / (1024**3)
            total_gb = mem.total / (1024**3)
            available_gb = mem.available / (1024**3)
            
            # Update progress bar
            progress = self.query_one("#mem-progress", ProgressBar)
            progress.update(progress=percent)
            
            # Update labels
            label = self.query_one("#mem-label", Label)
            label.update(f"[bold green]{used_gb:.1f} GB / {total_gb:.1f} GB ({percent:.1f}%)[/]")
            
            detail = self.query_one("#mem-detail", Label)
            detail.update(f"Available: {available_gb:.1f} GB")
        except Exception as e:
            pass
    
    def update_disk(self) -> None:
        """Update disk widget"""
        try:
            disk = psutil.disk_usage('/')
            percent = disk.percent
            used_gb = disk.used / (1024**3)
            total_gb = disk.total / (1024**3)
            free_gb = disk.free / (1024**3)
            
            # Update progress bar
            progress = self.query_one("#disk-progress", ProgressBar)
            progress.update(progress=percent)
            
            # Update labels
            label = self.query_one("#disk-label", Label)
            label.update(f"[bold green]{used_gb:.1f} GB / {total_gb:.1f} GB ({percent:.1f}%)[/]")
            
            detail = self.query_one("#disk-detail", Label)
            detail.update(f"Free: {free_gb:.1f} GB")
        except Exception as e:
            pass
    
    def update_network(self) -> None:
        """Update network widget"""
        try:
            net = psutil.net_io_counters()
            current_time = time.time()
            time_delta = current_time - self.last_time
            
            if time_delta > 0:
                # Calculate rates
                sent_rate = (net.bytes_sent - self.last_net.bytes_sent) / time_delta / 1024  # KB/s
                recv_rate = (net.bytes_recv - self.last_net.bytes_recv) / time_delta / 1024  # KB/s
            else:
                sent_rate = 0
                recv_rate = 0
            
            # Update labels
            sent_label = self.query_one("#net-sent", Label)
            recv_label = self.query_one("#net-recv", Label)
            
            sent_mb = net.bytes_sent / (1024**2)
            recv_mb = net.bytes_recv / (1024**2)
            
            sent_label.update(f"[bold green]↑ Sent: {sent_mb:.1f} MB[/] ({sent_rate:.1f} KB/s)")
            recv_label.update(f"[bold green]↓ Received: {recv_mb:.1f} MB[/] ({recv_rate:.1f} KB/s)")
            
            detail = self.query_one("#net-detail", Label)
            detail.update(f"Total: {(sent_mb + recv_mb):.1f} MB")
            
            # Update for next iteration
            self.last_net = net
            self.last_time = current_time
        except Exception as e:
            pass
    
    def update_processes(self) -> None:
        """Update process list"""
        try:
            # Get all processes
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x['cpu_percent'] or 0, reverse=True)
            
            # Format top 10
            process_list = self.query_one("#process-list", RichLog)
            process_list.clear()
            
            # Header
            process_list.write(f"[bold]{'PID':<8} {'NAME':<30} {'CPU%':<8} {'MEM%'}[/]")
            process_list.write("-" * 60)
            
            # Processes
            for proc in processes[:10]:
                pid = proc['pid']
                name = (proc['name'] or 'Unknown')[:29]
                cpu = proc['cpu_percent'] or 0
                mem = proc['memory_percent'] or 0
                
                # Color code high usage
                if cpu > 50:
                    cpu_str = f"[red]{cpu:.1f}[/]"
                elif cpu > 20:
                    cpu_str = f"[yellow]{cpu:.1f}[/]"
                else:
                    cpu_str = f"[green]{cpu:.1f}[/]"
                
                if mem > 10:
                    mem_str = f"[red]{mem:.1f}[/]"
                elif mem > 5:
                    mem_str = f"[yellow]{mem:.1f}[/]"
                else:
                    mem_str = f"[green]{mem:.1f}[/]"
                
                process_list.write(f"{pid:<8} {name:<30} {cpu_str:<15} {mem_str}")
        except Exception as e:
            pass

if __name__ == "__main__":
    app = SystemMonitor()
    app.run()