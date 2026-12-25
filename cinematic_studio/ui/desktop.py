"""Local desktop operator UI. Approval flags are read-only; no AI code is executed."""
import json
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from cinematic_studio.core.schema import ProductionContract
from cinematic_studio.ui.commands import build_render_command

class StudioWindow:
    def __init__(self, root):
        self.root = root
        root.title("Cinematic JSON Blender Studio")
        root.geometry("900x640")
        self.fields = {k: tk.StringVar() for k in ("production", "frames", "output", "blender", "inkscape", "audio")}
        self.status = tk.StringVar(value="Select a Production JSON manifest.")
        self.events = queue.Queue()
        self.process = None
        self._build()
        root.after(150, self._poll)

    def _build(self):
        panel = ttk.Frame(self.root, padding=12)
        panel.pack(fill="both", expand=True)
        rows = [
            ("Production JSON", "production", "file"),
            ("Frames directory", "frames", "dir"),
            ("Output MP4", "output", "save"),
            ("Blender executable (optional)", "blender", "file"),
            ("Inkscape executable (optional)", "inkscape", "file"),
            ("Reviewed WAV (if audio is approved)", "audio", "file"),
        ]
        for row, (label, key, kind) in enumerate(rows):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", pady=4)
            ttk.Entry(panel, textvariable=self.fields[key], width=78).grid(row=row, column=1, sticky="ew", padx=6)
            ttk.Button(panel, text="Browse", command=lambda k=key, t=kind: self._browse(k, t)).grid(row=row, column=2)
        buttons = ttk.Frame(panel)
        buttons.grid(row=6, column=0, columnspan=3, sticky="w", pady=8)
        self.validate_button = ttk.Button(buttons, text="Validate", command=self.validate)
        self.validate_button.pack(side="left", padx=(0, 6))
        self.render_button = ttk.Button(buttons, text="Render", command=self.render, state="disabled")
        self.render_button.pack(side="left", padx=(0, 6))
        self.cancel_button = ttk.Button(buttons, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_button.pack(side="left")
        ttk.Label(panel, textvariable=self.status, wraplength=850).grid(row=7, column=0, columnspan=3, sticky="w")
        self.log = tk.Text(panel, height=18, wrap="word")
        self.log.grid(row=8, column=0, columnspan=3, sticky="nsew", pady=8)
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(8, weight=1)

    def _browse(self, key, kind):
        if kind == "dir":
            path = filedialog.askdirectory()
        elif kind == "save":
            path = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4", "*.mp4")])
        else:
            path = filedialog.askopenfilename()
        if path:
            self.fields[key].set(path)

    def validate(self):
        self.render_button.configure(state="disabled")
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
            self.status.set("Invalid manifest: " + "; ".join(errors[:6]))
            return False
        data = result["data"]
        approval = data.get("approval", {})
        missing = [k for k in ("facts_approved", "storyboard_approved") if approval.get(k) is not True]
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
        if not self.fields["frames"].get().strip() or not self.fields["output"].get().strip():
            self.status.set("Frames directory and output MP4 are required.")
            return False
        self.status.set("Manifest valid and approval gates satisfied.")
        self.render_button.configure(state="normal")
        return True

    def render(self):
        if not self.validate():
            return
        command = build_render_command(
            sys.executable, self.fields["production"].get(), self.fields["frames"].get(),
            self.fields["output"].get(), blender_path=self.fields["blender"].get() or None,
            inkscape_path=self.fields["inkscape"].get() or None, audio_path=self.fields["audio"].get() or None,
        )
        self.render_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.status.set("Rendering…")
        threading.Thread(target=self._run, args=(command,), daemon=True).start()

    def _run(self, command):
        try:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, encoding="utf-8", errors="replace", shell=False)
            self.process = process
            for line in process.stdout:
                self.events.put(("line", line.rstrip()))
            self.events.put(("done", str(process.wait())))
        except OSError as exc:
            self.events.put(("error", str(exc)))

    def _poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "line":
                    self.log.insert("end", value + "\n")
                    self.log.see("end")
                else:
                    self.process = None
                    self.cancel_button.configure(state="disabled")
                    self.render_button.configure(state="normal")
                    self.status.set("Render succeeded." if kind == "done" and value == "0" else f"Render stopped: {value}")
        except queue.Empty:
            pass
        self.root.after(150, self._poll)

    def cancel(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            self.status.set("Cancellation requested. Use a fresh frames directory for a clean rerun.")

def main():
    root = tk.Tk()
    StudioWindow(root)
    root.mainloop()

if __name__ == "__main__":
    main()
