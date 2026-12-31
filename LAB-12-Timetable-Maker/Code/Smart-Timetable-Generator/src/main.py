"""Modern Desktop GUI for the Smart University Timetable Generator.

Built with CustomTkinter. All scheduling, validation, and AI logic stays
strictly separated inside src/scheduler.py and src/ai_assistant.py.
"""

import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Dict, List, Optional, Any

# Allow running directly via `python src/main.py`, `python -m src.main`, or frozen .exe
if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import customtkinter as ctk

from src.ai_assistant import AIAssistant, AIAssistantError
from src.classroom import Classroom
from src.course import Course
from src.instructor import Instructor
from src.scheduler import Scheduler, SchedulerError
from src.timetable import ScheduleEntry, Timetable

DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "sample_data.json"

COURSE_PALETTE = [
    ("#1E3A8A", "#BFDBFE"),  # Blue
    ("#065F46", "#A7F3D0"),  # Emerald
    ("#5B21B6", "#DDD6FE"),  # Violet
    ("#9A3412", "#FED7AA"),  # Orange
    ("#0E7490", "#A5F3FC"),  # Cyan
    ("#9D174D", "#FBCFE8"),  # Pink
    ("#3F6212", "#D9F99D"),  # Lime
    ("#854D0E", "#FEF08A"),  # Amber
]


class EditEntryDialog(ctk.CTkToplevel):
    """Modal dialog for editing a single scheduled class with live validation."""

    def __init__(
        self,
        parent: "TimetableApp",
        entry: ScheduleEntry,
        scheduler: Scheduler,
        timetable: Timetable,
    ) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.entry = entry
        self.scheduler = scheduler
        self.timetable = timetable

        self.title(f"Edit {entry.label} — {entry.section}")
        self.geometry("460x470")
        self.resizable(False, False)
        self.grab_set()

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 10))
        ctk.CTkLabel(
            header,
            text=f"Edit {entry.label}",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text=f"{entry.title}  •  Section {entry.section} (Size {entry.section_size})",
            text_color="gray",
        ).pack(anchor="w", pady=(2, 0))

        form = ctk.CTkFrame(self)
        form.pack(fill="x", padx=20, pady=8)

        ctk.CTkLabel(form, text="Day").pack(anchor="w", padx=16, pady=(14, 2))
        self.day_var = tk.StringVar(value=entry.day)
        ctk.CTkOptionMenu(form, values=timetable.days, variable=self.day_var).pack(
            fill="x", padx=16, pady=(0, 8)
        )

        ctk.CTkLabel(form, text="Time Slot").pack(anchor="w", padx=16, pady=(4, 2))
        self.slot_var = tk.StringVar(value=entry.time_slot)
        ctk.CTkOptionMenu(form, values=timetable.time_slots, variable=self.slot_var).pack(
            fill="x", padx=16, pady=(0, 8)
        )

        ctk.CTkLabel(form, text="Classroom").pack(anchor="w", padx=16, pady=(4, 2))
        room_values = list(scheduler.classrooms.keys())
        self.room_var = tk.StringVar(value=entry.room_number)
        ctk.CTkOptionMenu(form, values=room_values, variable=self.room_var).pack(
            fill="x", padx=16, pady=(0, 8)
        )

        ctk.CTkLabel(form, text="Instructor").pack(anchor="w", padx=16, pady=(4, 2))
        inst_values = list(scheduler.instructors.keys())
        self.inst_var = tk.StringVar(value=entry.instructor_id)
        ctk.CTkOptionMenu(form, values=inst_values, variable=self.inst_var).pack(
            fill="x", padx=16, pady=(0, 14)
        )

        self.status_label = ctk.CTkLabel(
            self,
            text="",
            wraplength=410,
            justify="left",
            text_color="#F87171",
            font=ctk.CTkFont(size=12),
        )
        self.status_label.pack(fill="x", padx=22, pady=(4, 8))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=20, pady=(4, 18))
        ctk.CTkButton(
            btns,
            text="Cancel",
            fg_color="transparent",
            border_width=1,
            command=self.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(
            btns,
            text="Validate & Save",
            command=self._save,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))

    def _save(self) -> None:
        ok, errors = self.scheduler.apply_edit(
            self.timetable,
            self.entry.entry_id,
            day=self.day_var.get(),
            time_slot=self.slot_var.get(),
            room_number=self.room_var.get(),
            instructor_id=self.inst_var.get(),
        )
        if not ok:
            self.status_label.configure(text="Edit rejected:\n• " + "\n• ".join(errors))
            return
        self.parent_app.refresh_all_views()
        self.parent_app.set_status(
            f"Updated {self.entry.label} → {self.day_var.get()} {self.slot_var.get()} ({self.room_var.get()})"
        )
        self.destroy()


class TimetableApp(ctk.CTk):
    """Main desktop application window."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Smart University Timetable Generator — CSE-301")
        self.geometry("1280x780")
        self.minsize(1060, 660)

        self.scheduler: Scheduler = self._load_initial_scheduler()
        self.timetable: Timetable = Timetable(
            days=self.scheduler.days, time_slots=self.scheduler.time_slots
        )
        self.course_colors: Dict[str, tuple[str, str]] = {}
        self.pending_ai_proposal: Optional[Dict[str, Any]] = None
        self.variant_counter = 0

        self._build_layout()
        self._auto_generate_initial()

    def _load_initial_scheduler(self) -> Scheduler:
        if DEFAULT_DATA_PATH.exists():
            return Scheduler.from_json(DEFAULT_DATA_PATH)
        return Scheduler(courses=[], instructors={}, classrooms={})

    def _color_for_course(self, code: str) -> tuple[str, str]:
        if code not in self.course_colors:
            idx = len(self.course_colors) % len(COURSE_PALETTE)
            self.course_colors[code] = COURSE_PALETTE[idx]
        return self.course_colors[code]

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)

        brand = ctk.CTkLabel(
            self.sidebar,
            text="Smart\nTimetable",
            font=ctk.CTkFont(size=22, weight="bold"),
            justify="left",
        )
        brand.pack(anchor="w", padx=20, pady=(24, 4))
        ctk.CTkLabel(
            self.sidebar,
            text="CSE-301  •  Lab 12",
            text_color="gray",
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w", padx=20, pady=(0, 22))

        self.nav_buttons: Dict[str, ctk.CTkButton] = {}
        for key, label in [
            ("timetable", "  Timetable Grid"),
            ("data", "  Manage Data"),
            ("ai", "  AI Assistant"),
            ("conflicts", "  Conflict Report"),
        ]:
            btn = ctk.CTkButton(
                self.sidebar,
                text=label,
                anchor="w",
                height=38,
                corner_radius=8,
                fg_color="transparent",
                hover_color=("gray80", "#2B2D42"),
                text_color=("gray10", "gray90"),
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=12, pady=4)
            self.nav_buttons[key] = btn

        spacer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        ctk.CTkButton(
            self.sidebar,
            text="Load JSON",
            height=32,
            fg_color="transparent",
            border_width=1,
            command=self.load_json_file,
        ).pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(
            self.sidebar,
            text="Save JSON",
            height=32,
            fg_color="transparent",
            border_width=1,
            command=self.save_json_file,
        ).pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(
            self.sidebar,
            text="Export CSV",
            height=32,
            command=self.export_csv_file,
        ).pack(fill="x", padx=16, pady=(4, 12))

        self.theme_switch = ctk.CTkSwitch(
            self.sidebar,
            text="Light Mode",
            command=self._toggle_theme,
        )
        self.theme_switch.pack(anchor="w", padx=18, pady=(0, 20))

        # Main Content Area
        self.main_area = ctk.CTkFrame(self, fg_color="transparent")
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=16, pady=(14, 6))
        self.main_area.grid_rowconfigure(0, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        self.views: Dict[str, ctk.CTkFrame] = {}
        self.views["timetable"] = self._build_timetable_view(self.main_area)
        self.views["data"] = self._build_data_view(self.main_area)
        self.views["ai"] = self._build_ai_view(self.main_area)
        self.views["conflicts"] = self._build_conflicts_view(self.main_area)

        # Status Bar
        self.status_bar = ctk.CTkFrame(self, height=30, corner_radius=0)
        self.status_bar.grid(row=1, column=1, sticky="ew")
        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Ready",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self.status_label.pack(side="left", padx=16, pady=4)

        self.show_view("timetable")

    def _toggle_theme(self) -> None:
        if self.theme_switch.get() == 1:
            ctk.set_appearance_mode("light")
        else:
            ctk.set_appearance_mode("dark")

    def show_view(self, name: str) -> None:
        for key, frame in self.views.items():
            if key == name:
                frame.grid(row=0, column=0, sticky="nsew")
                self.nav_buttons[key].configure(fg_color=("#CBD5E1", "#2563EB"))
            else:
                frame.grid_forget()
                self.nav_buttons[key].configure(fg_color="transparent")
        if name == "conflicts":
            self._refresh_conflicts_view()

    def set_status(self, message: str) -> None:
        self.status_label.configure(text=message)

    def _auto_generate_initial(self) -> None:
        if self.scheduler.courses:
            try:
                self.timetable = self.scheduler.generate_timetable(randomize=False)
                self.refresh_all_views()
                self.set_status(
                    f"Loaded {len(self.scheduler.courses)} courses and generated conflict-free timetable ({len(self.timetable.entries)} sessions)."
                )
            except SchedulerError as exc:
                self.refresh_all_views()
                self.set_status(f"Initial generation note: {exc}")

    # ------------------------------------------------------------------
    # View 1: Weekly Timetable Grid
    # ------------------------------------------------------------------
    def _build_timetable_view(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_rowconfigure(2, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # Header
        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(
            top,
            text="Weekly Timetable",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")

        actions = ctk.CTkFrame(top, fg_color="transparent")
        actions.pack(side="right")

        ctk.CTkLabel(actions, text="Section:", text_color="gray").pack(side="left", padx=(0, 6))
        self.section_filter = tk.StringVar(value="All")
        self.section_menu = ctk.CTkOptionMenu(
            actions,
            values=["All"],
            variable=self.section_filter,
            width=100,
            command=lambda _: self._refresh_grid(),
        )
        self.section_menu.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            actions,
            text="Generate",
            width=110,
            command=lambda: self.generate_timetable(randomize=False),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            actions,
            text="New Variant",
            width=120,
            fg_color="#7C3AED",
            hover_color="#6D28D9",
            command=lambda: self.generate_timetable(randomize=True),
        ).pack(side="left", padx=4)

        # Summary pills
        self.metrics_bar = ctk.CTkFrame(frame, fg_color="transparent")
        self.metrics_bar.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        # Scrollable grid
        self.grid_scroll = ctk.CTkScrollableFrame(frame, corner_radius=12)
        self.grid_scroll.grid(row=2, column=0, sticky="nsew")

        return frame

    def _refresh_metrics(self) -> None:
        for w in self.metrics_bar.winfo_children():
            w.destroy()

        conflicts = self.scheduler.find_conflicts(self.timetable)
        cards = [
            ("Courses", str(len(self.scheduler.courses)), "#2563EB"),
            ("Sessions", str(len(self.timetable.entries)), "#059669"),
            ("Rooms", str(len(self.scheduler.classrooms)), "#7C3AED"),
            (
                "Conflicts",
                str(len(conflicts)),
                "#10B981" if not conflicts else "#EF4444",
            ),
        ]
        for label, value, color in cards:
            pill = ctk.CTkFrame(self.metrics_bar, corner_radius=10, height=58)
            pill.pack(side="left", expand=True, fill="x", padx=5)
            ctk.CTkLabel(pill, text=label, text_color="gray", font=ctk.CTkFont(size=11)).pack(
                anchor="w", padx=14, pady=(8, 0)
            )
            ctk.CTkLabel(
                pill,
                text=value,
                text_color=color,
                font=ctk.CTkFont(size=20, weight="bold"),
            ).pack(anchor="w", padx=14, pady=(0, 8))

    def _refresh_grid(self) -> None:
        for w in self.grid_scroll.winfo_children():
            w.destroy()

        sections = sorted({c.section for c in self.scheduler.courses})
        self.section_menu.configure(values=["All"] + sections)
        selected_section = self.section_filter.get()
        if selected_section not in (["All"] + sections):
            self.section_filter.set("All")
            selected_section = "All"

        days = self.timetable.days
        slots = self.timetable.time_slots

        self.grid_scroll.grid_columnconfigure(0, weight=0, minsize=115)
        for col in range(1, len(days) + 1):
            self.grid_scroll.grid_columnconfigure(col, weight=1, minsize=175)

        # Header row
        ctk.CTkLabel(
            self.grid_scroll,
            text="Time Slot",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="gray",
        ).grid(row=0, column=0, padx=6, pady=8, sticky="nsew")

        for col, day in enumerate(days, start=1):
            hdr = ctk.CTkFrame(self.grid_scroll, corner_radius=8, fg_color=("#E2E8F0", "#1E293B"))
            hdr.grid(row=0, column=col, padx=4, pady=6, sticky="ew")
            ctk.CTkLabel(hdr, text=day, font=ctk.CTkFont(size=13, weight="bold")).pack(pady=6)

        # Time slot rows
        for r_idx, slot in enumerate(slots, start=1):
            slot_box = ctk.CTkFrame(
                self.grid_scroll, corner_radius=8, fg_color=("#F1F5F9", "#1E293B")
            )
            slot_box.grid(row=r_idx, column=0, padx=4, pady=4, sticky="nsew")
            ctk.CTkLabel(
                slot_box,
                text=slot,
                font=ctk.CTkFont(size=12, weight="bold"),
            ).pack(expand=True, pady=18, padx=6)

            for c_idx, day in enumerate(days, start=1):
                cell = ctk.CTkFrame(
                    self.grid_scroll,
                    corner_radius=8,
                    fg_color=("#F8FAFC", "#0F172A"),
                    border_width=1,
                    border_color=("#CBD5E1", "#1E293B"),
                )
                cell.grid(row=r_idx, column=c_idx, padx=4, pady=4, sticky="nsew")

                entries = [
                    e
                    for e in self.timetable.get_entries_at(day, slot)
                    if selected_section == "All" or e.section == selected_section
                ]
                if not entries:
                    ctk.CTkLabel(
                        cell,
                        text="Free",
                        text_color="gray",
                        font=ctk.CTkFont(size=11),
                    ).pack(expand=True, pady=20)
                else:
                    for entry in entries:
                        bg, fg = self._color_for_course(entry.course_code)
                        inst = self.scheduler.instructors.get(entry.instructor_id)
                        inst_short = inst.name if inst else entry.instructor_id
                        card = ctk.CTkFrame(cell, corner_radius=8, fg_color=bg)
                        card.pack(fill="x", padx=5, pady=4)

                        title_lbl = ctk.CTkLabel(
                            card,
                            text=f"{entry.label}  •  {entry.room_number}",
                            text_color="#FFFFFF",
                            font=ctk.CTkFont(size=12, weight="bold"),
                            anchor="w",
                        )
                        title_lbl.pack(fill="x", padx=8, pady=(6, 0))

                        sub_lbl = ctk.CTkLabel(
                            card,
                            text=f"{entry.section}  |  {inst_short}",
                            text_color=fg,
                            font=ctk.CTkFont(size=11),
                            anchor="w",
                        )
                        sub_lbl.pack(fill="x", padx=8, pady=(0, 6))

                        for widget in (card, title_lbl, sub_lbl):
                            widget.bind(
                                "<Button-1>",
                                lambda _ev, en=entry: EditEntryDialog(
                                    self, en, self.scheduler, self.timetable
                                ),
                            )
                            widget.configure(cursor="hand2")

    # ------------------------------------------------------------------
    # View 2: Manage Data (Courses, Instructors, Classrooms, Slots)
    # ------------------------------------------------------------------
    def _build_data_view(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="Manage Data", font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        self.data_tabs = ctk.CTkTabview(frame)
        self.data_tabs.grid(row=1, column=0, sticky="nsew")
        for tab_name in ("Courses", "Instructors", "Classrooms", "Days & Slots"):
            self.data_tabs.add(tab_name)

        self._build_courses_tab(self.data_tabs.tab("Courses"))
        self._build_instructors_tab(self.data_tabs.tab("Instructors"))
        self._build_classrooms_tab(self.data_tabs.tab("Classrooms"))
        self._build_slots_tab(self.data_tabs.tab("Days & Slots"))
        return frame

    def _build_courses_tab(self, tab: ctk.CTkFrame) -> None:
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)

        self.courses_list = ctk.CTkScrollableFrame(tab, label_text="Current Courses")
        self.courses_list.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=8)

        form = ctk.CTkFrame(tab)
        form.grid(row=0, column=1, sticky="nsew", pady=8)
        ctk.CTkLabel(form, text="Add Course", font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 8)
        )

        self.c_code = ctk.CTkEntry(form, placeholder_text="Course Code (e.g. SE-301)")
        self.c_title = ctk.CTkEntry(form, placeholder_text="Course Title")
        self.c_credits = ctk.CTkEntry(form, placeholder_text="Credit Hours (3 or 4)")
        self.c_theory = ctk.CTkEntry(form, placeholder_text="Theory Sessions / Week (e.g. 3)")
        self.c_lab = ctk.CTkEntry(form, placeholder_text="Lab Sessions / Week (0 or 1)")
        self.c_inst = ctk.CTkEntry(form, placeholder_text="Instructor ID (e.g. INS-01)")
        self.c_section = ctk.CTkEntry(form, placeholder_text="Section (e.g. SE-A)")
        self.c_size = ctk.CTkEntry(form, placeholder_text="Section Size (e.g. 40)")

        for entry in (
            self.c_code,
            self.c_title,
            self.c_credits,
            self.c_theory,
            self.c_lab,
            self.c_inst,
            self.c_section,
            self.c_size,
        ):
            entry.pack(fill="x", padx=16, pady=4)

        ctk.CTkButton(form, text="Add Course", command=self._add_course).pack(
            fill="x", padx=16, pady=(12, 16)
        )

    def _add_course(self) -> None:
        try:
            course = Course(
                course_code=self.c_code.get().strip(),
                title=self.c_title.get().strip() or self.c_code.get().strip(),
                credit_hours=int(self.c_credits.get().strip() or "3"),
                theory_sessions=int(self.c_theory.get().strip() or "3"),
                lab_sessions=int(self.c_lab.get().strip() or "0"),
                instructor_id=self.c_inst.get().strip(),
                section=self.c_section.get().strip() or "SE-A",
                section_size=int(self.c_size.get().strip() or "35"),
            )
        except ValueError as exc:
            messagebox.showerror("Invalid Course", str(exc))
            return

        if course.instructor_id not in self.scheduler.instructors:
            messagebox.showerror(
                "Unknown Instructor",
                f"Instructor ID '{course.instructor_id}' not found. Add them first.",
            )
            return

        self.scheduler.courses.append(course)
        self._refresh_data_lists()
        self.set_status(f"Added course {course.course_code}. Click 'Generate' to rebuild.")

    def _delete_course(self, idx: int) -> None:
        removed = self.scheduler.courses.pop(idx)
        self._refresh_data_lists()
        self.set_status(f"Removed course {removed.course_code}.")

    def _build_instructors_tab(self, tab: ctk.CTkFrame) -> None:
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)

        self.instructors_list = ctk.CTkScrollableFrame(tab, label_text="Current Instructors")
        self.instructors_list.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=8)

        form = ctk.CTkFrame(tab)
        form.grid(row=0, column=1, sticky="nsew", pady=8)
        ctk.CTkLabel(form, text="Add Instructor", font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 8)
        )
        self.i_id = ctk.CTkEntry(form, placeholder_text="Instructor ID (e.g. INS-04)")
        self.i_name = ctk.CTkEntry(form, placeholder_text="Full Name")
        self.i_id.pack(fill="x", padx=16, pady=6)
        self.i_name.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(
            form,
            text="New instructors default to available across all configured days and slots.",
            text_color="gray",
            wraplength=260,
            justify="left",
        ).pack(anchor="w", padx=16, pady=4)
        ctk.CTkButton(form, text="Add Instructor", command=self._add_instructor).pack(
            fill="x", padx=16, pady=14
        )

    def _add_instructor(self) -> None:
        inst_id = self.i_id.get().strip()
        name = self.i_name.get().strip()
        if not inst_id or not name:
            messagebox.showerror("Invalid Instructor", "Both ID and Name are required.")
            return
        self.scheduler.instructors[inst_id] = Instructor(
            instructor_id=inst_id,
            name=name,
            available_slots={d: list(self.scheduler.time_slots) for d in self.scheduler.days},
        )
        self._refresh_data_lists()
        self.set_status(f"Added instructor {name} ({inst_id}).")

    def _build_classrooms_tab(self, tab: ctk.CTkFrame) -> None:
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)

        self.rooms_list = ctk.CTkScrollableFrame(tab, label_text="Current Classrooms")
        self.rooms_list.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=8)

        form = ctk.CTkFrame(tab)
        form.grid(row=0, column=1, sticky="nsew", pady=8)
        ctk.CTkLabel(form, text="Add Classroom", font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 8)
        )
        self.r_num = ctk.CTkEntry(form, placeholder_text="Room Number (e.g. R-103)")
        self.r_cap = ctk.CTkEntry(form, placeholder_text="Capacity (e.g. 50)")
        self.r_type = tk.StringVar(value="Lecture")
        self.r_num.pack(fill="x", padx=16, pady=6)
        self.r_cap.pack(fill="x", padx=16, pady=6)
        ctk.CTkOptionMenu(form, values=["Lecture", "Lab"], variable=self.r_type).pack(
            fill="x", padx=16, pady=6
        )
        ctk.CTkButton(form, text="Add Classroom", command=self._add_classroom).pack(
            fill="x", padx=16, pady=14
        )

    def _add_classroom(self) -> None:
        try:
            room = Classroom(
                room_number=self.r_num.get().strip(),
                capacity=int(self.r_cap.get().strip() or "40"),
                room_type=self.r_type.get(),
            )
        except ValueError as exc:
            messagebox.showerror("Invalid Classroom", str(exc))
            return
        self.scheduler.classrooms[room.room_number] = room
        self._refresh_data_lists()
        self.set_status(f"Added room {room.room_number} ({room.room_type}, cap {room.capacity}).")

    def _build_slots_tab(self, tab: ctk.CTkFrame) -> None:
        form = ctk.CTkFrame(tab)
        form.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            form, text="Working Days (comma-separated)", font=ctk.CTkFont(weight="bold")
        ).pack(anchor="w", padx=18, pady=(18, 4))
        self.days_entry = ctk.CTkEntry(form)
        self.days_entry.pack(fill="x", padx=18, pady=(0, 12))

        ctk.CTkLabel(
            form, text="Time Slots (comma-separated)", font=ctk.CTkFont(weight="bold")
        ).pack(anchor="w", padx=18, pady=(6, 4))
        self.slots_entry = ctk.CTkEntry(form)
        self.slots_entry.pack(fill="x", padx=18, pady=(0, 16))

        ctk.CTkButton(
            form,
            text="Apply Days & Time Slots",
            command=self._apply_slots,
            width=200,
        ).pack(anchor="w", padx=18, pady=(0, 12))

        ctk.CTkLabel(
            form,
            text="Tip: After changing days or slots, click 'Generate' in the Timetable Grid view to rebuild.",
            text_color="gray",
        ).pack(anchor="w", padx=18)

    def _apply_slots(self) -> None:
        days = [d.strip() for d in self.days_entry.get().split(",") if d.strip()]
        slots = [s.strip() for s in self.slots_entry.get().split(",") if s.strip()]
        if not days or not slots:
            messagebox.showerror("Invalid Slots", "Please enter at least one day and one time slot.")
            return
        self.scheduler.days = days
        self.scheduler.time_slots = slots
        self.timetable.days = list(days)
        self.timetable.time_slots = list(slots)
        self._refresh_grid()
        self.set_status(f"Updated schedule configuration: {len(days)} days × {len(slots)} slots.")

    def _refresh_data_lists(self) -> None:
        # Courses
        for w in self.courses_list.winfo_children():
            w.destroy()
        for idx, c in enumerate(self.scheduler.courses):
            row = ctk.CTkFrame(self.courses_list, corner_radius=8)
            row.pack(fill="x", pady=4, padx=4)
            info = (
                f"{c.course_code} — {c.title}\n"
                f"{c.credit_hours} cr ({c.theory_sessions}T + {c.lab_sessions}L)  •  "
                f"{c.instructor_id}  •  {c.section} (size {c.section_size})"
            )
            ctk.CTkLabel(row, text=info, justify="left", anchor="w").pack(
                side="left", padx=12, pady=8, expand=True, fill="x"
            )
            ctk.CTkButton(
                row,
                text="Delete",
                width=64,
                height=26,
                fg_color="#DC2626",
                hover_color="#B91C1C",
                command=lambda i=idx: self._delete_course(i),
            ).pack(side="right", padx=10)

        # Instructors
        for w in self.instructors_list.winfo_children():
            w.destroy()
        for ins in self.scheduler.instructors.values():
            row = ctk.CTkFrame(self.instructors_list, corner_radius=8)
            row.pack(fill="x", pady=4, padx=4)
            ctk.CTkLabel(
                row,
                text=f"{ins.instructor_id} — {ins.name}  (Assigned: {', '.join(ins.assigned_courses) or 'None'})",
                anchor="w",
            ).pack(fill="x", padx=12, pady=10)

        # Classrooms
        for w in self.rooms_list.winfo_children():
            w.destroy()
        for rm in self.scheduler.classrooms.values():
            row = ctk.CTkFrame(self.rooms_list, corner_radius=8)
            row.pack(fill="x", pady=4, padx=4)
            ctk.CTkLabel(
                row,
                text=f"{rm.room_number}  •  {rm.room_type}  •  Capacity: {rm.capacity}",
                anchor="w",
            ).pack(fill="x", padx=12, pady=10)

        # Slots entries
        self.days_entry.delete(0, "end")
        self.days_entry.insert(0, ", ".join(self.scheduler.days))
        self.slots_entry.delete(0, "end")
        self.slots_entry.insert(0, ", ".join(self.scheduler.time_slots))

    # ------------------------------------------------------------------
    # View 3: Online AI Assistant
    # ------------------------------------------------------------------
    def _build_ai_view(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_rowconfigure(3, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="AI Timetable Assistant", font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 2))
        ctk.CTkLabel(
            frame,
            text="Online AI proposes edits from natural language. Every proposal is strictly validated by the scheduler before you can apply it.",
            text_color="gray",
        ).grid(row=1, column=0, sticky="w", pady=(0, 12))

        config = ctk.CTkFrame(frame, corner_radius=12)
        config.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(config, text="Provider:").pack(side="left", padx=(14, 6), pady=12)
        self.ai_provider = tk.StringVar(value="gemini")
        ctk.CTkOptionMenu(config, values=["gemini", "openai"], variable=self.ai_provider, width=110).pack(
            side="left", padx=(0, 14)
        )
        ctk.CTkLabel(config, text="API Key:").pack(side="left", padx=(0, 6))
        self.ai_key_entry = ctk.CTkEntry(
            config,
            placeholder_text="Paste key here or set GEMINI_API_KEY / OPENAI_API_KEY env var",
            show="*",
            width=420,
        )
        self.ai_key_entry.pack(side="left", fill="x", expand=True, padx=(0, 14), pady=12)

        body = ctk.CTkFrame(frame, corner_radius=12)
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(
            body, text="Describe the change you want:", font=ctk.CTkFont(weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(16, 4))

        self.ai_prompt = ctk.CTkTextbox(body, height=85)
        self.ai_prompt.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
        self.ai_prompt.insert("1.0", "Move SCD Lab to Tuesday 10:00-11:00 in Lab-1")

        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))
        self.ai_propose_btn = ctk.CTkButton(
            btn_row,
            text="Ask AI to Propose Change",
            fg_color="#7C3AED",
            hover_color="#6D28D9",
            command=self._request_ai_proposal,
        )
        self.ai_propose_btn.pack(side="left")

        self.ai_apply_btn = ctk.CTkButton(
            btn_row,
            text="Confirm & Apply Proposal",
            state="disabled",
            fg_color="#059669",
            hover_color="#047857",
            command=self._apply_ai_proposal,
        )
        self.ai_apply_btn.pack(side="left", padx=10)

        self.ai_output = ctk.CTkTextbox(body, state="disabled")
        self.ai_output.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 16))

        return frame

    def _set_ai_output(self, text: str) -> None:
        self.ai_output.configure(state="normal")
        self.ai_output.delete("1.0", "end")
        self.ai_output.insert("1.0", text)
        self.ai_output.configure(state="disabled")

    def _request_ai_proposal(self) -> None:
        prompt = self.ai_prompt.get("1.0", "end").strip()
        provider = self.ai_provider.get()
        api_key = self.ai_key_entry.get().strip() or None

        self.pending_ai_proposal = None
        self.ai_apply_btn.configure(state="disabled")
        self.ai_propose_btn.configure(state="disabled", text="Contacting AI...")
        self._set_ai_output("Sending request to online AI service...")

        def worker() -> None:
            try:
                assistant = AIAssistant(provider=provider, api_key=api_key)
                instructors_info = [
                    {"instructor_id": i.instructor_id, "name": i.name}
                    for i in self.scheduler.instructors.values()
                ]
                proposal = assistant.propose_change(
                    prompt,
                    self.timetable,
                    rooms=list(self.scheduler.classrooms.keys()),
                    instructors=instructors_info,
                )
                self.after(0, lambda p=proposal: self._handle_ai_proposal(p))
            except (AIAssistantError, ValueError) as exc:
                self.after(0, lambda err=str(exc): self._handle_ai_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _handle_ai_error(self, error_msg: str) -> None:
        self.ai_propose_btn.configure(state="normal", text="Ask AI to Propose Change")
        self._set_ai_output(f"AI Request Error:\n{error_msg}")
        self.set_status("AI proposal failed.")

    def _handle_ai_proposal(self, proposal: Dict[str, Any]) -> None:
        self.ai_propose_btn.configure(state="normal", text="Ask AI to Propose Change")
        target = self.timetable.get_entry(proposal["entry_id"])
        if target is None:
            self._set_ai_output(
                f"INVALID PROPOSAL:\nAI referenced unknown entry_id '{proposal['entry_id']}'."
            )
            return

        candidate = ScheduleEntry(
            entry_id=target.entry_id,
            course_code=target.course_code,
            title=target.title,
            session_type=target.session_type,
            instructor_id=proposal["instructor_id"],
            room_number=proposal["room_number"],
            section=target.section,
            day=proposal["day"],
            time_slot=proposal["time_slot"],
            section_size=target.section_size,
        )
        ok, errors = self.scheduler.validate_entry(
            candidate, self.timetable, ignore_entry_id=target.entry_id
        )

        lines = [
            f"Proposed Change for {target.label} ({target.section}):",
            f"  Current : {target.day} {target.time_slot} | Room {target.room_number} | {target.instructor_id}",
            f"  Proposed: {candidate.day} {candidate.time_slot} | Room {candidate.room_number} | {candidate.instructor_id}",
            f"  Summary : {proposal.get('explanation', 'N/A')}",
            "",
        ]
        if ok:
            lines.append("Validation Result: PASSED — No conflicts detected.")
            lines.append("Click 'Confirm & Apply Proposal' to update the timetable.")
            self.pending_ai_proposal = proposal
            self.ai_apply_btn.configure(state="normal")
            self.set_status("AI proposal passed constraint validation.")
        else:
            lines.append("Validation Result: REJECTED — Conflicts detected:")
            for err in errors:
                lines.append(f"  • {err}")
            self.pending_ai_proposal = None
            self.ai_apply_btn.configure(state="disabled")
            self.set_status("AI proposal rejected due to scheduling conflicts.")

        self._set_ai_output("\n".join(lines))

    def _apply_ai_proposal(self) -> None:
        if not self.pending_ai_proposal:
            return
        p = self.pending_ai_proposal
        ok, errors = self.scheduler.apply_edit(
            self.timetable,
            p["entry_id"],
            day=p["day"],
            time_slot=p["time_slot"],
            room_number=p["room_number"],
            instructor_id=p["instructor_id"],
        )
        if not ok:
            messagebox.showerror("Edit Rejected", "\n".join(errors))
            return
        self.pending_ai_proposal = None
        self.ai_apply_btn.configure(state="disabled")
        self.refresh_all_views()
        self.show_view("timetable")
        self.set_status("AI proposal confirmed and applied.")

    # ------------------------------------------------------------------
    # View 4: Conflict Report
    # ------------------------------------------------------------------
    def _build_conflicts_view(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="Conflict Report & Validation", font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        self.conflict_box = ctk.CTkTextbox(frame, font=ctk.CTkFont(size=13))
        self.conflict_box.grid(row=1, column=0, sticky="nsew")
        return frame

    def _refresh_conflicts_view(self) -> None:
        conflicts = self.scheduler.find_conflicts(self.timetable)
        self.conflict_box.configure(state="normal")
        self.conflict_box.delete("1.0", "end")
        if not self.timetable.entries:
            self.conflict_box.insert("1.0", "No timetable generated yet.")
        elif not conflicts:
            self.conflict_box.insert(
                "1.0",
                "ALL CHECKS PASSED!\n\n"
                f"Checked {len(self.timetable.entries)} scheduled sessions against all 6 constraints:\n"
                "  ✓ Instructor overlap\n"
                "  ✓ Room overlap\n"
                "  ✓ Student section overlap\n"
                "  ✓ Instructor availability\n"
                "  ✓ Room capacity\n"
                "  ✓ Room type (Lab vs Lecture)\n",
            )
        else:
            self.conflict_box.insert(
                "1.0",
                f"FOUND {len(conflicts)} CONFLICT(S):\n\n"
                + "\n".join(f"  • {err}" for err in conflicts),
            )
        self.conflict_box.configure(state="disabled")

    # ------------------------------------------------------------------
    # Actions: Generate, Save, Load, Export
    # ------------------------------------------------------------------
    def generate_timetable(self, randomize: bool = False) -> None:
        try:
            seed = None
            if randomize:
                self.variant_counter += 1
                seed = self.variant_counter * 101 + len(self.timetable.entries)
            self.timetable = self.scheduler.generate_timetable(randomize=randomize, seed=seed)
            self.refresh_all_views()
            mode = f"variant #{self.variant_counter}" if randomize else "default"
            self.set_status(
                f"Generated {mode} conflict-free timetable ({len(self.timetable.entries)} sessions)."
            )
        except SchedulerError as exc:
            messagebox.showerror("Generation Failed", str(exc))
            self.set_status("Generation failed — check constraints.")

    def load_json_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Open Timetable Data JSON",
            initialdir=str(PROJECT_ROOT / "data"),
            filetypes=[("JSON Files", "*.json")],
        )
        if not path:
            return
        try:
            self.scheduler = Scheduler.from_json(path)
            self.timetable = Timetable.load_json(path)
            if not self.timetable.entries and self.scheduler.courses:
                self.timetable = self.scheduler.generate_timetable()
            self.refresh_all_views()
            self.set_status(f"Loaded {Path(path).name}")
        except Exception as exc:
            messagebox.showerror("Load Error", str(exc))

    def save_json_file(self) -> None:
        conflicts = self.scheduler.find_conflicts(self.timetable)
        if conflicts:
            messagebox.showerror(
                "Cannot Save Invalid Timetable",
                "Resolve all conflicts before saving:\n• " + "\n• ".join(conflicts),
            )
            return
        path = filedialog.asksaveasfilename(
            title="Save Timetable JSON",
            defaultextension=".json",
            initialdir=str(PROJECT_ROOT / "data"),
            filetypes=[("JSON Files", "*.json")],
        )
        if not path:
            return
        self.timetable.save_json(path, extra_data=self.scheduler.to_data_dict())
        self.set_status(f"Saved timetable to {Path(path).name}")

    def export_csv_file(self) -> None:
        if not self.timetable.entries:
            messagebox.showwarning("Empty Timetable", "Generate a timetable before exporting CSV.")
            return
        path = filedialog.asksaveasfilename(
            title="Export Timetable CSV",
            defaultextension=".csv",
            initialdir=str(PROJECT_ROOT / "data"),
            filetypes=[("CSV Files", "*.csv")],
        )
        if not path:
            return
        names = {i.instructor_id: i.name for i in self.scheduler.instructors.values()}
        self.timetable.export_csv(path, instructor_names=names)
        self.set_status(f"Exported CSV to {Path(path).name}")

    def refresh_all_views(self) -> None:
        self._refresh_metrics()
        self._refresh_grid()
        self._refresh_data_lists()
        self._refresh_conflicts_view()


def main() -> None:
    app = TimetableApp()
    app.mainloop()


if __name__ == "__main__":
    main()
