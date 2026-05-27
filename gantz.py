import json
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.font_manager as fm
import numpy as np

class TimelineGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Project Timeline Creator")
        self.root.geometry("1200x700")

        # ---------- Data ----------
        self.tasks = []   # each task: dict with name, start, end, color
        self.next_id = 1

        # Default font settings
        self.font_family = "sans-serif"
        self.font_size = 10
        self.font_weight = "normal"   # 'normal' or 'bold'

        # Week range (auto if None)
        self.user_min_week = tk.DoubleVar(value=None)
        self.user_max_week = tk.DoubleVar(value=None)
        self.auto_range = tk.BooleanVar(value=True)

        # Set up UI
        self.create_widgets()
        # Add some example tasks (matching your timeline)
        self.add_example_tasks()
        self.update_timeline()

    # ------------------------------------------------------------
    # UI Creation
    # ------------------------------------------------------------
    def create_widgets(self):
        # Main container
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True)

        # Left panel: controls
        left_frame = ttk.Frame(main_paned, width=350)
        main_paned.add(left_frame, weight=1)

        # Right panel: timeline canvas
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=3)

        # ----- Task list (Treeview) -----
        task_frame = ttk.LabelFrame(left_frame, text="Tasks", padding=5)
        task_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        columns = ("Name", "Start", "End", "Color")
        self.tree = ttk.Treeview(task_frame, columns=columns, show="headings", height=10)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=80 if col != "Name" else 150)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Task buttons
        btn_frame = ttk.Frame(task_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="Add Task", command=self.add_task_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Edit Task", command=self.edit_task_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Delete Task", command=self.delete_task).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Pick Color", command=self.pick_color_for_selected).pack(side=tk.LEFT, padx=2)

        # ----- Font settings -----
        font_frame = ttk.LabelFrame(left_frame, text="Font Settings", padding=5)
        font_frame.pack(fill=tk.X, pady=5)

        # Font family
        ttk.Label(font_frame, text="Family:").grid(row=0, column=0, sticky="w", padx=2, pady=2)
        self.font_family_var = tk.StringVar(value=self.font_family)
        families = sorted([f.name for f in fm.fontManager.ttflist if f.name])[:50]  # limit for performance
        family_combo = ttk.Combobox(font_frame, textvariable=self.font_family_var, values=families, width=20)
        family_combo.grid(row=0, column=1, padx=2, pady=2)
        family_combo.bind("<<ComboboxSelected>>", lambda e: self.update_fonts())

        # Font size
        ttk.Label(font_frame, text="Size:").grid(row=1, column=0, sticky="w", padx=2, pady=2)
        self.font_size_var = tk.IntVar(value=self.font_size)
        size_spin = ttk.Spinbox(font_frame, from_=6, to=20, textvariable=self.font_size_var, width=5)
        size_spin.grid(row=1, column=1, sticky="w", padx=2, pady=2)
        size_spin.bind("<<Increment>>", lambda e: self.update_fonts())
        size_spin.bind("<<Decrement>>", lambda e: self.update_fonts())

        # Bold
        self.bold_var = tk.BooleanVar(value=(self.font_weight == "bold"))
        bold_cb = ttk.Checkbutton(font_frame, text="Bold", variable=self.bold_var, command=self.update_fonts)
        bold_cb.grid(row=2, column=0, columnspan=2, sticky="w", padx=2, pady=2)

        # ----- Week Range control -----
        range_frame = ttk.LabelFrame(left_frame, text="Week Range", padding=5)
        range_frame.pack(fill=tk.X, pady=5)

        self.auto_range_var = tk.BooleanVar(value=True)
        auto_cb = ttk.Checkbutton(range_frame, text="Auto range", variable=self.auto_range_var,
                                  command=self.toggle_auto_range)
        auto_cb.grid(row=0, column=0, columnspan=2, sticky="w")

        ttk.Label(range_frame, text="Min week:").grid(row=1, column=0, sticky="w")
        self.min_week_entry = ttk.Entry(range_frame, textvariable=self.user_min_week, state="disabled", width=8)
        self.min_week_entry.grid(row=1, column=1, sticky="w")
        ttk.Label(range_frame, text="Max week:").grid(row=2, column=0, sticky="w")
        self.max_week_entry = ttk.Entry(range_frame, textvariable=self.user_max_week, state="disabled", width=8)
        self.max_week_entry.grid(row=2, column=1, sticky="w")

        # ----- Buttons for timeline update & export -----
        action_frame = ttk.Frame(left_frame)
        action_frame.pack(fill=tk.X, pady=10)
        ttk.Button(action_frame, text="Update Timeline", command=self.update_timeline).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Export as PNG", command=self.export_png).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Export Profile", command=self.export_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Import Profile", command=self.import_profile).pack(side=tk.LEFT, padx=5)

        # ----- Matplotlib figure for timeline -----
        self.fig = Figure(figsize=(7, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # ------------------------------------------------------------
    # Font update
    # ------------------------------------------------------------
    def update_fonts(self):
        self.font_family = self.font_family_var.get()
        self.font_size = self.font_size_var.get()
        self.font_weight = "bold" if self.bold_var.get() else "normal"
        self.update_timeline()

    def toggle_auto_range(self):
        auto = self.auto_range_var.get()
        state = "disabled" if auto else "normal"
        self.min_week_entry.config(state=state)
        self.max_week_entry.config(state=state)
        self.update_timeline()

    # ------------------------------------------------------------
    # Task management
    # ------------------------------------------------------------
    def add_example_tasks(self):
        example_tasks = [
            ("1. Slurry Prep & Al₂O₃ Doping", 0.0, 1.2, "#1f77b4"),
            ("2. Coating, Drying & Phys. Char.", 1.2, 2.4, "#ff7f0e"),
            ("3. Electrochemical Screening", 2.4, 3.8, "#2ca02c"),
            ("4. Assemble CDI Cell & Baseline", 3.8, 5.2, "#d62728"),
            ("5. CDI Desalination RSM Opt.", 5.2, 6.8, "#9467bd"),
            ("6. Long-term Cycling & Regen.", 6.8, 8.4, "#8c564b"),
            ("7. Data Synthesis & Reporting", 8.4, 10.0, "#e377c2"),
        ]
        for name, start, end, color in example_tasks:
            task_id = self.next_id
            self.tasks.append({
                "id": task_id,
                "name": name,
                "start": start,
                "end": end,
                "color": color
            })
            self.tree.insert("", tk.END, iid=str(task_id), values=(name, start, end, color))
            self.next_id += 1

    def _refresh_task_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for task in self.tasks:
            self.tree.insert("", tk.END, iid=str(task["id"]), values=(task["name"], task["start"], task["end"], task["color"]))

    def _build_profile_data(self):
        return {
            "tasks": self.tasks,
            "next_id": self.next_id,
            "font_family": self.font_family,
            "font_size": self.font_size,
            "font_weight": self.font_weight,
            "auto_range": self.auto_range_var.get(),
            "user_min_week": self.user_min_week.get(),
            "user_max_week": self.user_max_week.get(),
        }

    def _apply_profile_data(self, profile_data):
        tasks = profile_data.get("tasks", [])
        if not isinstance(tasks, list):
            raise ValueError("Invalid profile: tasks must be a list")

        cleaned_tasks = []
        for index, task in enumerate(tasks, start=1):
            if not isinstance(task, dict):
                raise ValueError(f"Invalid task at position {index}")
            cleaned_tasks.append({
                "id": int(task.get("id", index)),
                "name": str(task["name"]),
                "start": float(task["start"]),
                "end": float(task["end"]),
                "color": str(task.get("color", "#1f77b4")),
            })

        self.tasks = cleaned_tasks
        self.next_id = int(profile_data.get("next_id", (max((task["id"] for task in cleaned_tasks), default=0) + 1)))
        self.font_family = str(profile_data.get("font_family", self.font_family))
        self.font_size = int(profile_data.get("font_size", self.font_size))
        self.font_weight = str(profile_data.get("font_weight", self.font_weight))

        min_week = profile_data.get("user_min_week", None)
        max_week = profile_data.get("user_max_week", None)
        if min_week is None:
            self.user_min_week.set(0.0)
        else:
            self.user_min_week.set(float(min_week))
        if max_week is None:
            self.user_max_week.set(0.0)
        else:
            self.user_max_week.set(float(max_week))

        self.font_family_var.set(self.font_family)
        self.font_size_var.set(self.font_size)
        self.bold_var.set(self.font_weight == "bold")

        self.auto_range_var.set(bool(profile_data.get("auto_range", True)))
        self.toggle_auto_range()

        self._refresh_task_tree()
        self.update_timeline()

    def export_profile(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            title="Export Profile"
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as file_handle:
                json.dump(self._build_profile_data(), file_handle, indent=2)
            messagebox.showinfo("Exported", f"Profile saved to {file_path}")
        except OSError as error:
            messagebox.showerror("Export failed", f"Could not save profile:\n{error}")

    def import_profile(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json")],
            title="Import Profile"
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as file_handle:
                profile_data = json.load(file_handle)
            self._apply_profile_data(profile_data)
            messagebox.showinfo("Imported", f"Profile loaded from {file_path}")
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror("Import failed", f"Could not load profile:\n{error}")

    def add_task_dialog(self):
        self._task_dialog("Add New Task", None)

    def edit_task_dialog(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No selection", "Please select a task to edit.")
            return
        # Treeview item id (iid) stores the task id as string
        try:
            task_id = int(selected[0])
        except ValueError:
            messagebox.showerror("Error", "Unable to determine task id for editing.")
            return
        self._task_dialog("Edit Task", task_id)

    def _task_dialog(self, title, task_id):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("300x250")
        dialog.transient(self.root)
        dialog.grab_set()

        if task_id is None:
            task_data = {"name": "", "start": 0.0, "end": 1.0, "color": "#1f77b4"}
        else:
            task_data = next(t for t in self.tasks if t['id'] == task_id).copy()

        tk.Label(dialog, text="Task Name:").pack(pady=5)
        name_entry = tk.Entry(dialog, width=30)
        name_entry.insert(0, task_data['name'])
        name_entry.pack()

        tk.Label(dialog, text="Start Week:").pack(pady=5)
        start_entry = tk.Entry(dialog, width=10)
        start_entry.insert(0, str(task_data['start']))
        start_entry.pack()

        tk.Label(dialog, text="End Week:").pack(pady=5)
        end_entry = tk.Entry(dialog, width=10)
        end_entry.insert(0, str(task_data['end']))
        end_entry.pack()

        # Color picker button
        color_var = tk.StringVar(value=task_data['color'])
        def choose_color():
            color_code = colorchooser.askcolor(title="Choose color", initialcolor=color_var.get())
            if color_code[1]:
                color_var.set(color_code[1])
        tk.Button(dialog, text="Pick Color", command=choose_color).pack(pady=5)

        def save():
            name = name_entry.get().strip()
            if not name:
                messagebox.showerror("Error", "Task name cannot be empty")
                return
            try:
                start = float(start_entry.get())
                end = float(end_entry.get())
                if start > end:
                    messagebox.showerror("Error", "Start week must be <= End week")
                    return
            except ValueError:
                messagebox.showerror("Error", "Start and End must be numbers")
                return

            if task_id is None:
                # Add new
                new_id = self.next_id
                new_task = {
                    "id": new_id,
                    "name": name,
                    "start": start,
                    "end": end,
                    "color": color_var.get()
                }
                self.tasks.append(new_task)
                self.tree.insert("", tk.END, iid=str(new_id), values=(name, start, end, color_var.get()))
                self.next_id += 1
            else:
                # Update existing
                for t in self.tasks:
                    if t['id'] == task_id:
                        t['name'] = name
                        t['start'] = start
                        t['end'] = end
                        t['color'] = color_var.get()
                        # Update treeview using iid
                        try:
                            self.tree.item(str(task_id), values=(name, start, end, color_var.get()))
                        except Exception:
                            # fallback: update by searching name
                            for item in self.tree.get_children():
                                if self.tree.item(item)['values'][0] == task_data['name']:
                                    self.tree.item(item, values=(name, start, end, color_var.get()))
                                    break
                        break
            dialog.destroy()
            self.update_timeline()

        tk.Button(dialog, text="Save", command=save).pack(pady=10)

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            return
        confirm = messagebox.askyesno("Confirm Delete", "Delete selected task?")
        if not confirm:
            return
        for sel in selected:
            # sel is the iid we set when inserting (string of task id)
            try:
                task_id = int(sel)
            except ValueError:
                # fallback: remove by name
                values = self.tree.item(sel)['values']
                task_name = values[0]
                self.tasks = [t for t in self.tasks if t['name'] != task_name]
                self.tree.delete(sel)
                continue
            self.tasks = [t for t in self.tasks if t['id'] != task_id]
            self.tree.delete(sel)
        self.update_timeline()

    def pick_color_for_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No selection", "Select a task first.")
            return
        # Get current color from the task
        sel = selected[0]
        values = self.tree.item(sel)['values']
        current_color = values[3]
        color_code = colorchooser.askcolor(title="Pick task color", initialcolor=current_color)
        if color_code[1]:
            new_color = color_code[1]
            # Update in tasks list by id
            try:
                task_id = int(sel)
            except ValueError:
                task_id = None
            if task_id is not None:
                for t in self.tasks:
                    if t['id'] == task_id:
                        t['color'] = new_color
                        break
            else:
                # fallback: update by name
                task_name = values[0]
                for t in self.tasks:
                    if t['name'] == task_name:
                        t['color'] = new_color
                        break
            # Update treeview
            self.tree.item(sel, values=(values[0], values[1], values[2], new_color))
            self.update_timeline()

    # ------------------------------------------------------------
    # Timeline drawing
    # ------------------------------------------------------------
    def draw_timeline(self):
        self.ax.clear()
        if not self.tasks:
            self.ax.text(0.5, 0.5, "No tasks to display", transform=self.ax.transAxes, ha='center')
            self.canvas.draw()
            return

        # Determine week range
        if self.auto_range_var.get():
            all_starts = [t['start'] for t in self.tasks]
            all_ends = [t['end'] for t in self.tasks]
            week_min = min(0, min(all_starts))
            week_max = max(all_ends)
        else:
            week_min = self.user_min_week.get()
            week_max = self.user_max_week.get()
            if week_min is None or week_max is None or week_min >= week_max:
                messagebox.showerror("Range Error", "Invalid manual week range. Using auto.")
                week_min = min(0, min(t['start'] for t in self.tasks))
                week_max = max(t['end'] for t in self.tasks)

        # Use tasks in insertion order for y-order
        sorted_tasks = list(self.tasks)

        # Font properties for text
        font_props = {'family': self.font_family, 'size': self.font_size, 'weight': self.font_weight}

        # Draw horizontal bars
        for i, task in enumerate(sorted_tasks):
            start = task['start']
            duration = task['end'] - start
            self.ax.barh(i, duration, left=start, color=task['color'], edgecolor='black', linewidth=0.5)
            # Add task name if bar is wide enough
            if duration > 0.2 * (week_max - week_min):
                self.ax.text(start + duration/2, i, task['name'],
                             ha='center', va='center', fontdict=font_props, color='white')

        # Y-axis: task names
        self.ax.set_yticks(range(len(sorted_tasks)))
        y_labels = [t['name'] for t in sorted_tasks]
        self.ax.set_yticklabels(y_labels, fontdict=font_props)

        # Invert y-axis so the first (insertion-order) task appears at the top
        self.ax.invert_yaxis()

        # X-axis label and title
        self.ax.set_xlabel("Week", fontdict=font_props)
        self.ax.set_title("Project Timeline", fontdict={'family': self.font_family,
                                                        'size': self.font_size+2,
                                                        'weight': 'bold'})

        # Grid and limits
        self.ax.set_xlim(week_min, week_max)
        self.ax.xaxis.grid(True, linestyle='--', alpha=0.6)
        self.ax.set_axisbelow(True)

        self.fig.tight_layout()
        self.canvas.draw()

    def update_timeline(self):
        self.draw_timeline()

    def export_png(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".png",
                                                 filetypes=[("PNG files", "*.png")])
        if file_path:
            self.fig.savefig(file_path, dpi=150, bbox_inches="tight")
            messagebox.showinfo("Exported", f"Timeline saved to {file_path}")


# ------------------------------------------------------------
# Run the application
# ------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = TimelineGUI(root)
    root.mainloop()