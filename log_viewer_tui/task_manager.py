import sys
import json
from datetime import datetime
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem, QComboBox,
    QLabel, QMessageBox, QInputDialog
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

class TaskManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.tasks = []
        self.data_file = Path("tasks.json")
        self.load_tasks()
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Task Manager")
        self.setGeometry(100, 100, 800, 600)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Title
        title = QLabel("📋 Task Manager")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)
        
        # Input section
        input_layout = QHBoxLayout()
        
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Enter new task...")
        self.task_input.returnPressed.connect(self.add_task)
        input_layout.addWidget(self.task_input)
        
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["Low", "Medium", "High"])
        self.priority_combo.setCurrentText("Medium")
        input_layout.addWidget(self.priority_combo)
        
        self.category_combo = QComboBox()
        self.category_combo.addItems(["Work", "Personal", "Shopping", "Health", "Other"])
        input_layout.addWidget(self.category_combo)
        
        add_button = QPushButton("➕ Add Task")
        add_button.clicked.connect(self.add_task)
        add_button.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px;")
        input_layout.addWidget(add_button)
        
        main_layout.addLayout(input_layout)
        
        # Filter section
        filter_layout = QHBoxLayout()
        
        filter_label = QLabel("Filter:")
        filter_layout.addWidget(filter_label)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Active", "Completed", "High Priority", "Work", "Personal"])
        self.filter_combo.currentTextChanged.connect(self.filter_tasks)
        filter_layout.addWidget(self.filter_combo)
        
        filter_layout.addStretch()
        
        stats_label = QLabel()
        stats_label.setObjectName("stats_label")
        self.stats_label = stats_label
        filter_layout.addWidget(stats_label)
        
        main_layout.addLayout(filter_layout)
        
        # Task list
        self.task_list = QListWidget()
        self.task_list.itemClicked.connect(self.on_task_clicked)
        main_layout.addWidget(self.task_list)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        complete_button = QPushButton("✓ Mark Complete")
        complete_button.clicked.connect(self.toggle_complete)
        complete_button.setStyleSheet("background-color: #2196F3; color: white; padding: 8px;")
        button_layout.addWidget(complete_button)
        
        edit_button = QPushButton("✏️ Edit")
        edit_button.clicked.connect(self.edit_task)
        edit_button.setStyleSheet("background-color: #FF9800; color: white; padding: 8px;")
        button_layout.addWidget(edit_button)
        
        delete_button = QPushButton("🗑️ Delete")
        delete_button.clicked.connect(self.delete_task)
        delete_button.setStyleSheet("background-color: #f44336; color: white; padding: 8px;")
        button_layout.addWidget(delete_button)
        
        clear_button = QPushButton("Clear Completed")
        clear_button.clicked.connect(self.clear_completed)
        button_layout.addWidget(clear_button)
        
        main_layout.addLayout(button_layout)
        
        # Update display
        self.update_task_list()
        self.update_stats()
    
    def add_task(self):
        """Add a new task"""
        task_text = self.task_input.text().strip()
        
        if not task_text:
            QMessageBox.warning(self, "Empty Task", "Please enter a task description.")
            return
        
        task = {
            "id": len(self.tasks) + 1,
            "text": task_text,
            "completed": False,
            "priority": self.priority_combo.currentText(),
            "category": self.category_combo.currentText(),
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.tasks.append(task)
        self.save_tasks()
        self.update_task_list()
        self.update_stats()
        
        # Clear input
        self.task_input.clear()
        self.task_input.setFocus()
    
    def update_task_list(self):
        """Update the task list display"""
        self.task_list.clear()
        
        # Apply filter
        filter_text = self.filter_combo.currentText()
        filtered_tasks = self.get_filtered_tasks(filter_text)
        
        if not filtered_tasks:
            item = QListWidgetItem("No tasks to display")
            item.setForeground(QColor(150, 150, 150))
            self.task_list.addItem(item)
            return
        
        for task in filtered_tasks:
            # Create display text
            completed_mark = "✓" if task["completed"] else "○"
            priority_emoji = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}[task["priority"]]
            
            display_text = f"{completed_mark} {priority_emoji} [{task['category']}] {task['text']}"
            
            item = QListWidgetItem(display_text)
            item.setData(Qt.UserRole, task["id"])
            
            # Style completed tasks
            if task["completed"]:
                item.setForeground(QColor(100, 100, 100))
                font = item.font()
                font.setStrikeOut(True)
                item.setFont(font)
            else:
                # Color by priority
                if task["priority"] == "High":
                    item.setForeground(QColor(255, 80, 80))
                elif task["priority"] == "Medium":
                    item.setForeground(QColor(255, 165, 0))
                else:
                    item.setForeground(QColor(80, 200, 120))
            
            self.task_list.addItem(item)
    
    def get_filtered_tasks(self, filter_text):
        """Get filtered task list"""
        if filter_text == "All":
            return self.tasks
        elif filter_text == "Active":
            return [t for t in self.tasks if not t["completed"]]
        elif filter_text == "Completed":
            return [t for t in self.tasks if t["completed"]]
        elif filter_text == "High Priority":
            return [t for t in self.tasks if t["priority"] == "High" and not t["completed"]]
        elif filter_text in ["Work", "Personal", "Shopping", "Health", "Other"]:
            return [t for t in self.tasks if t["category"] == filter_text]
        return self.tasks
    
    def filter_tasks(self):
        """Filter tasks based on selection"""
        self.update_task_list()
    
    def on_task_clicked(self, item):
        """Handle task click"""
        pass  # Selection is handled automatically
    
    def get_selected_task(self):
        """Get the currently selected task"""
        current_item = self.task_list.currentItem()
        if not current_item:
            return None
        
        task_id = current_item.data(Qt.UserRole)
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        return None
    
    def toggle_complete(self):
        """Toggle task completion status"""
        task = self.get_selected_task()
        if not task:
            QMessageBox.warning(self, "No Selection", "Please select a task.")
            return
        
        task["completed"] = not task["completed"]
        self.save_tasks()
        self.update_task_list()
        self.update_stats()
    
    def edit_task(self):
        """Edit selected task"""
        task = self.get_selected_task()
        if not task:
            QMessageBox.warning(self, "No Selection", "Please select a task.")
            return
        
        new_text, ok = QInputDialog.getText(
            self,
            "Edit Task",
            "Enter new task description:",
            text=task["text"]
        )
        
        if ok and new_text.strip():
            task["text"] = new_text.strip()
            self.save_tasks()
            self.update_task_list()
    
    def delete_task(self):
        """Delete selected task"""
        task = self.get_selected_task()
        if not task:
            QMessageBox.warning(self, "No Selection", "Please select a task.")
            return
        
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete this task?\n\n{task['text']}",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.tasks.remove(task)
            self.save_tasks()
            self.update_task_list()
            self.update_stats()
    
    def clear_completed(self):
        """Clear all completed tasks"""
        completed_count = sum(1 for t in self.tasks if t["completed"])
        
        if completed_count == 0:
            QMessageBox.information(self, "No Completed Tasks", "There are no completed tasks to clear.")
            return
        
        reply = QMessageBox.question(
            self,
            "Confirm Clear",
            f"Are you sure you want to delete {completed_count} completed task(s)?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.tasks = [t for t in self.tasks if not t["completed"]]
            self.save_tasks()
            self.update_task_list()
            self.update_stats()
    
    def update_stats(self):
        """Update statistics label"""
        total = len(self.tasks)
        completed = sum(1 for t in self.tasks if t["completed"])
        active = total - completed
        
        self.stats_label.setText(f"Total: {total} | Active: {active} | Completed: {completed}")
    
    def save_tasks(self):
        """Save tasks to file"""
        with open(self.data_file, 'w') as f:
            json.dump(self.tasks, f, indent=2)
    
    def load_tasks(self):
        """Load tasks from file"""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r') as f:
                    self.tasks = json.load(f)
            except:
                self.tasks = []
        else:
            self.tasks = []

def main():
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    window = TaskManager()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()