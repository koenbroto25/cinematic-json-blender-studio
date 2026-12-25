"""Project-oriented local desktop UI over the durable CLI orchestrator.

Human approval fields remain read-only: this UI never grants approval and never
executes AI-provided code. Long-running renders execute in a child process.
"""
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from cinematic_studio.core.project import Project, ProjectError, create_project, open_project
from cinematic_studio.core.schema import ProductionContract
from cinematic_studio.ui.commands import build_orchestrator_command


class StudioWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Cinematic JSON Blender Studio")
        root.geometry("1180x820")
        root.minsize(920, 680)
        self.project: Project | None = None
        self.process: subprocess.Popen | None = None
        self.events: queue.Queue = queue.Queue()
        self.fields = {
            key: tk.StringVar() for key in
            ("production", "workspace", "output", "blender", "inkscape", "audio")
        }
        self.project_status = tk.StringVar(value="No project open")
        self.status = tk.StringVar(value="Open or create a project to begin.")
        self._build()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(150, self._poll)

    def _build(self) -> None:
        shell = ttk.Frame(self.root, padding=10)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x")
        ttk.Label(header, text="Cinematic JSON Blender Studio", font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Label(header, textvariable=self.project_status).pack(side="right")
        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True, pady=(10, 6))
        self.project_tab = ttk.Frame(self.tabs, padding=12)
        self.production_tab = ttk.Frame(self.tabs, padding=12)
        self.render_tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.project_tab, text="Project & Sources")
        self.tabs.add(self.production_tab, text="Production JSON")
        self.tabs.add(self.render_tab, text="Render & Jobs")
        self._build_project_tab()
        self._build_production_tab()
        self._build_render_tab()
        ttk.Label(shell, textvariable=self.status, wraplength=1100).pack(fill="x")

    def _build_project_tab(self) -> None:
        tab = self.project_tab
        actions = ttk.Frame(tab)
        actions.pack(fill="x", pady=(0, 10))
        ttk.Button(actions, text="New Project", command=self.new_project).pack(side="left", padx=3)
        ttk.Button(actions, text="Open Project", command=self.open_project_dialog).pack(side="left", padx=3)
        ttk.Button(actions, text="Import Source", command=self.import_source).pack(side="left", padx=3)
        ttk.Button(actions, text="Refresh", command=self.refresh_sources).pack(side="left", padx=3)
        self.project_path = tk.StringVar(value="")
        ttk.Label(tab, textvariable=self.project_path, wraplength=1080).pack(fill="x", pady=4)
        ttk.Label(tab, text="Imported sources (content hash and project-relative path are recorded):").pack(anchor="w", pady=(12, 4))
        self.sources = ttk.Treeview(tab, columns=("kind", "sha", "path"), show="headings", height=18)
        for col, title, width in (("kind", "Kind", 110), ("sha", "SHA-256", 300), ("path", "Project path", 580)):
            self.sources.heading(col, text=title)
            self.sources.column(col, width=width, anchor="w")
        self.sources.pack(fill="both", expand=True)
        workflow = ttk.LabelFrame(tab, text="Manual LLM handoff — Kilo Code / VS Code", padding=8)
        workflow.pack(fill="x", pady=(10, 0))
        ttk.Label(workflow, text="Brief / task context").grid(row=0, column=0, sticky="nw")
        self.brief = tk.Text(workflow, height=3, wrap="word")
        self.brief.grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Button(workflow, text="Prepare Prompt", command=self.prepare_prompt).grid(row=0, column=2, padx=3)
        self.run_id = tk.StringVar(value="")
        ttk.Label(workflow, text="LLM run UUID").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(workflow, textvariable=self.run_id).grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(workflow, text="Import Response", command=self.import_response).grid(row=1, column=2, padx=3)
        decisions = ttk.Frame(workflow)
        decisions.grid(row=2, column=1, sticky="w", pady=5)
        for decision in ("APPROVE", "REQUEST_REVISION", "REJECT"):
            ttk.Button(decisions, text=decision.replace("_", " ").title(),
                       command=lambda value=decision: self.decide_run(value)).pack(side="left", padx=3)
        workflow.columnconfigure(1, weight=1)

    def prepare_prompt(self) -> None:
        if not self.project:
            self.status.set("Create or open a project before preparing an LLM prompt.")
            return
        brief = self.brief.get("1.0", "end-1c").strip()
        if not brief:
            self.status.set("Enter a brief/task context first.")
            return
        output = self.project.root / "sources" / "prompts" / "brief-analysis-prompt.txt"
        command = [sys.executable, "-m", "cinematic_studio", "agent-prepare",
                   "--project", str(self.project.root), "--brief", brief, "--output", str(output)]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30, shell=False)
            if result.returncode != 0:
                raise RuntimeError(result.stderr or result.stdout)
            payload = json.loads(result.stdout)
            self.run_id.set(payload["run_id"])
            messagebox.showinfo("Prompt ready", f"Prompt saved to:\\n{output}\\n\\nOpen this file in Kilo Code/VS Code and run the prompt manually.")
            self.status.set(f"Manual LLM run prepared: {payload['run_id']}")
        except (OSError, subprocess.SubprocessError, RuntimeError, json.JSONDecodeError, KeyError) as exc:
            messagebox.showerror("Prompt preparation failed", str(exc))

    def import_response(self) -> None:
        if not self.project or not self.run_id.get().strip():
            self.status.set("Open a project and provide the LLM run UUID first.")
            return
        response = filedialog.askopenfilename(title="Select saved LLM response", filetypes=[("JSON response", "*.json"), ("Text", "*.txt"), ("All files", "*.*")])
        if not response:
            return
        command = [sys.executable, "-m", "cinematic_studio", "agent-import",
                   "--project", str(self.project.root), "--run-id", self.run_id.get().strip(),
                   "--response", response]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30, shell=False)
            if result.stdout:
                self.log.insert("end", result.stdout + "\\n")
            if result.returncode not in (0, 1):
                raise RuntimeError(result.stderr or result.stdout)
            self.status.set("LLM response imported. Review validation results before deciding.")
        except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
            messagebox.showerror("Response import failed", str(exc))

    def decide_run(self, decision: str) -> None:
        if not self.project or not self.run_id.get().strip():
            self.status.set("Open a project and provide the LLM run UUID first.")
            return
        note = ""
        if decision != "APPROVE":
            note = simpledialog.askstring("Human decision note", "Enter the revision/rejection reason:") or ""
            if not note.strip():
                self.status.set("A reason is required for revision or rejection.")
                return
        if decision == "APPROVE" and not messagebox.askyesno("Confirm human approval", "Approve this imported LLM task response? This does not approve a final Production JSON render."):
            return
        command = [sys.executable, "-m", "cinematic_studio", "agent-decide",
                   "--project", str(self.project.root), "--run-id", self.run_id.get().strip(),
                   "--decision", decision, "--note", note]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30, shell=False)
            if result.returncode != 0:
                raise RuntimeError(result.stderr or result.stdout)
            self.status.set(f"LLM run decision recorded: {decision}")
            self.log.insert("end", result.stdout + "\\n")
        except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
            messagebox.showerror("Decision failed", str(exc))


    def _build_production_tab(self) -> None:
        tab = self.production_tab
        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="Open Production JSON", command=self.load_production).pack(side="left", padx=3)
        ttk.Button(bar, text="Save JSON", command=self.save_production).pack(side="left", padx=3)
        ttk.Button(bar, text="Validate", command=self.validate).pack(side="left", padx=3)
        ttk.Label(tab, text="Edit declarative JSON only. Imported code/scripts are never executed. Approval flags must be set by the responsible human outside this editor.").pack(anchor="w", pady=(0, 6))
        self.editor = tk.Text(tab, wrap="none", undo=True, font=("Consolas", 10))
        self.editor.pack(fill="both", expand=True)
        yscroll = ttk.Scrollbar(self.editor, orient="vertical", command=self.editor.yview)
        self.editor.configure(yscrollcommand=yscroll.set)
        yscroll.pack(side="right", fill="y")

    def _build_render_tab(self) -> None:
        tab = self.render_tab
        rows = [
            ("Production JSON", "production", "file"),
            ("Persistent job workspace", "workspace", "dir"),
            ("Final MP4 destination", "output", "save"),
            ("Blender executable (optional)", "blender", "file"),
            ("Inkscape executable (optional)", "inkscape", "file"),
            ("Reviewed WAV (optional)", "audio", "file"),
        ]
        for row, (label, key, kind) in enumerate(rows):
            ttk.Label(tab, text=label).grid(row=row, column=0, sticky="w", pady=5)
            ttk.Entry(tab, textvariable=self.fields[key]).grid(row=row, column=1, sticky="ew", padx=8)
            ttk.Button(tab, text="Browse", command=lambda k=key, t=kind: self._browse(k, t)).grid(row=row, column=2)
        controls = ttk.Frame(tab)
        controls.grid(row=len(rows), column=0, columnspan=3, sticky="w", pady=12)
        self.validate_button = ttk.Button(controls, text="Validate", command=self.validate)
        self.validate_button.pack(side="left", padx=3)
        self.render_button = ttk.Button(controls, text="Run Production", command=self.render, state="disabled")
        self.render_button.pack(side="left", padx=3)
        self.resume_button = ttk.Button(controls, text="Retry / Resume Failed Job", command=self.resume, state="disabled")
        self.resume_button.pack(side="left", padx=3)
        self.cancel_button = ttk.Button(controls, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_button.pack(side="left", padx=3)
        ttk.Button(controls, text="Generate Gemini Narration", command=self.generate_gemini_narration).pack(side="left", padx=3)
        ttk.Button(controls, text="Open Reviewed WAV", command=self.open_reviewed_audio).pack(side="left", padx=3)
        self.job_id = tk.StringVar(value="")
        ttk.Label(tab, text="Job UUID (optional; required to retry a specific failed job):").grid(row=len(rows)+1, column=0, sticky="w", pady=5)
        ttk.Entry(tab, textvariable=self.job_id).grid(row=len(rows)+1, column=1, sticky="ew", padx=8)
        ttk.Label(tab, text="Run log and durable job events").grid(row=len(rows)+2, column=0, columnspan=3, sticky="w", pady=(10, 4))
        self.log = tk.Text(tab, height=18, wrap="word", font=("Consolas", 9))
        self.log.grid(row=len(rows)+3, column=0, columnspan=3, sticky="nsew")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(len(rows)+3, weight=1)

    def _browse(self, key: str, kind: str) -> None:
        if kind == "dir":
            path = filedialog.askdirectory()
        elif kind == "save":
            path = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4 video", "*.mp4")])
        else:
            path = filedialog.askopenfilename()
        if path:
            self.fields[key].set(path)
            if key == "production":
                self.load_production_from_path(Path(path))

    def new_project(self) -> None:
        root = filedialog.askdirectory(title="Choose an empty project folder")
        if not root:
            return
        try:
            self.project = create_project(Path(root))
            self._project_changed()
        except (OSError, ProjectError) as exc:
            messagebox.showerror("Create project failed", str(exc))

    def open_project_dialog(self) -> None:
        root = filedialog.askdirectory(title="Select a project folder containing project.json")
        if not root:
            return
        try:
            self.project = open_project(Path(root))
            self._project_changed()
        except (OSError, ProjectError) as exc:
            messagebox.showerror("Open project failed", str(exc))

    def _project_changed(self) -> None:
        assert self.project is not None
        self.project_status.set(f"Project: {self.project.load().get('title', self.project.root.name)}")
        self.project_path.set(str(self.project.root))
        self.fields["workspace"].set(str(self.project.root / "job-workspace"))
        self.refresh_sources()

    def refresh_sources(self) -> None:
        for item in self.sources.get_children():
            self.sources.delete(item)
        if not self.project:
            return
        try:
            manifest = json.loads((self.project.manifests_dir / "sources.json").read_text(encoding="utf-8"))
            for source in manifest.get("sources", []):
                self.sources.insert("", "end", values=(source.get("kind"), source.get("sha256"), source.get("path")))
        except (OSError, json.JSONDecodeError) as exc:
            self.status.set(f"Could not read source manifest: {exc}")

    def import_source(self) -> None:
        if not self.project:
            messagebox.showinfo("Project required", "Create or open a project first.")
            return
        path = filedialog.askopenfilename(title="Select source file")
        if not path:
            return
        source = Path(path)
        source_id = simpledialog.askstring("Source ID", "Enter a unique safe ID:", initialvalue=source.stem.replace(" ", "-"))
        if not source_id:
            return
        suffix = source.suffix.lower()
        kind = {".txt": "prompt", ".md": "prompt", ".json": "json", ".csv": "csv",
                ".xlsx": "spreadsheet", ".xls": "spreadsheet", ".pdf": "pdf",
                ".png": "image", ".jpg": "image", ".jpeg": "image", ".webp": "image"}.get(suffix, "other")
        try:
            digest = self.project.add_source(source_id, kind, source)
            self.refresh_sources()
            self.status.set(f"Source imported. SHA-256: {digest}")
        except (OSError, ProjectError) as exc:
            messagebox.showerror("Import failed", str(exc))

    def load_production(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if path:
            self.load_production_from_path(Path(path))

    def load_production_from_path(self, path: Path) -> None:
        try:
            content = path.read_text(encoding="utf-8")
            json.loads(content)
        except (OSError, json.JSONDecodeError) as exc:
            messagebox.showerror("Open JSON failed", str(exc))
            return
        self.fields["production"].set(str(path))
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", content)
        self.status.set("Production JSON loaded. Validate before rendering.")

    def save_production(self) -> bool:
        path_text = self.fields["production"].get().strip()
        if not path_text:
            path_text = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
            if not path_text:
                return False
            self.fields["production"].set(path_text)
        try:
            data = json.loads(self.editor.get("1.0", "end-1c"))
            Path(path_text).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except (OSError, json.JSONDecodeError) as exc:
            messagebox.showerror("Save JSON failed", str(exc))
            return False
        return True

    def validate(self) -> bool:
        self.render_button.configure(state="disabled")
        if self.editor.get("1.0", "end-1c").strip() and not self.save_production():
            return False
        source = self.fields["production"].get().strip()
        if not source:
            self.status.set("Production JSON path is required.")
            return False
        try:
            result = ProductionContract().load_and_validate(Path(source))
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self.status.set(f"Cannot load manifest: {exc}")
            return False
        errors = result.get("schema", []) + result.get("semantic", [])
        if errors:
            self.status.set("Invalid manifest: " + "; ".join(errors[:8]))
            return False
        data = result["data"]
        approval = data.get("approval", {})
        missing = [key for key in ("facts_approved", "storyboard_approved") if approval.get(key) is not True]
        if data.get("audio") is not None:
            if approval.get("audio_approved") is not True:
                missing.append("audio_approved")
            if not self.fields["audio"].get().strip():
                missing.append("reviewed WAV path")
        elif self.fields["audio"].get().strip():
            self.status.set("WAV supplied but manifest has no audio section.")
            return False
        if missing:
            self.status.set("Human approval/input missing: " + ", ".join(missing))
            return False
        for key in ("workspace", "output"):
            if not self.fields[key].get().strip():
                self.status.set(f"{key} path is required.")
                return False
        self.status.set("Production JSON valid; required human approval flags are present.")
        self.render_button.configure(state="normal")
        return True

    def _start(self, resume: bool = False) -> None:
        if not self.validate():
            return
        command = build_orchestrator_command(
            sys.executable, self.fields["production"].get(), self.fields["workspace"].get(),
            self.fields["output"].get(), blender_path=self.fields["blender"].get() or None,
            inkscape_path=self.fields["inkscape"].get() or None, audio_path=self.fields["audio"].get() or None,
            job_id=self.job_id.get().strip() or None, resume=resume,
        )
        self.render_button.configure(state="disabled")
        self.resume_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.status.set("Production job running. Job events are persisted in the workspace.")
        threading.Thread(target=self._run, args=(command,), daemon=True).start()

    def render(self) -> None:
        self._start(False)

    def resume(self) -> None:
        if not self.job_id.get().strip():
            self.status.set("Enter the UUID of a FAILED/CANCELLED job before retrying.")
            return
        self._start(True)

    def _run(self, command: list[str]) -> None:
        try:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, encoding="utf-8", errors="replace", shell=False)
            self.process = process
            assert process.stdout is not None
            for line in process.stdout:
                self.events.put(("line", line.rstrip()))
            self.events.put(("done", str(process.wait())))
        except OSError as exc:
            self.events.put(("error", str(exc)))

    def _poll(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "line":
                    self.log.insert("end", value + "\n")
                    self.log.see("end")
                    try:
                        event = json.loads(value)
                        if event.get("job_id"):
                            self.job_id.set(event["job_id"])
                    except json.JSONDecodeError:
                        pass
                else:
                    self.process = None
                    self.cancel_button.configure(state="disabled")
                    self.render_button.configure(state="normal")
                    self.resume_button.configure(state="normal" if kind == "done" and value != "0" else "disabled")
                    self.status.set("Production job succeeded." if kind == "done" and value == "0" else f"Production job stopped: {value}")
        except queue.Empty:
            pass
        self.root.after(150, self._poll)

    def cancel(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            self.status.set("Cancellation requested. The job will be marked failed if interrupted; retry uses a fresh isolated attempt.")

    def generate_gemini_narration(self) -> None:
        transcript = filedialog.askopenfilename(title="Select approved narration transcript", filetypes=[("Text", "*.txt"), ("All files", "*.*")])
        if not transcript:
            return
        output = filedialog.asksaveasfilename(title="Save generated WAV", defaultextension=".wav", filetypes=[("WAV audio", "*.wav")])
        if not output:
            return
        env_file = filedialog.askopenfilename(title="Select local .env file (optional)", filetypes=[("Environment file", ".env"), ("All files", "*.*")])
        command = [sys.executable, "-m", "cinematic_studio", "gemini-narrate", "--text-file", transcript, "--output", output, "--manifest", str(Path(output).with_suffix(".tts-manifest.json"))]
        if env_file:
            command.extend(["--env-file", env_file])
        self.status.set("Gemini TTS generation started. A random configured credential is selected for this generation; keys are never shown.")
        self.cancel_button.configure(state="normal")
        threading.Thread(target=self._run, args=(command,), daemon=True).start()

    def open_reviewed_audio(self) -> None:
        path = self.fields["audio"].get().strip()
        if not path or not Path(path).is_file():
            path = filedialog.askopenfilename(title="Select WAV to review", filetypes=[("WAV audio", "*.wav")])
        if not path:
            return
        try:
            if sys.platform == "win32":
                import os
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path], shell=False)
            self.status.set("Opened audio in the system player. Human listening approval remains your decision.")
        except OSError as exc:
            messagebox.showerror("Could not open audio", str(exc))
    def close(self) -> None:
        if self.process is not None and self.process.poll() is None:
            if not messagebox.askyesno("Render is running", "Terminate the active render and close?"):
                return
            self.process.terminate()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    StudioWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
