"""Project-oriented local desktop UI over the durable CLI orchestrator.

Destructive actions require an explicit desktop confirmation and a one-use,
process-local approval grant. AI-provided code is never executed.
"""
from __future__ import annotations

import hashlib
import json
import os
import queue
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from cinematic_studio.core.project import Project, ProjectError, create_project, open_project
from cinematic_studio.core.schema import ProductionContract
from cinematic_studio.ui.commands import build_orchestrator_command
from cinematic_studio.ui.control_center import ControlCenterService, ControlCenterError


class StudioWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Cinematic JSON Blender Studio")
        root.geometry("1180x820")
        root.minsize(920, 680)
        self.project: Project | None = None
        self.control_service: ControlCenterService | None = None
        self.process: subprocess.Popen | None = None
        self.events: queue.Queue = queue.Queue()
        self._owner_grants: dict[str, dict] = {}
        self._inspected_patch_ids: dict[str, str] = {}
        self._nim_probe_running = False
        self.fields = {
            key: tk.StringVar() for key in
            ("production", "workspace", "output", "blender", "inkscape", "audio")
        }
        self.project_status = tk.StringVar(value="No project open")
        self.status = tk.StringVar(value="Open or create a project to begin.")
        self._build()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(150, self._poll)


    def _issue_owner_approval(self, action: str, resource: str) -> dict:
        token = secrets.token_urlsafe(32)
        grant = {
            "action": action, "resource": resource, "owner_approved": True,
            "grant_id": token, "approved_by": "local-desktop-user",
            "approved_at": datetime.now(timezone.utc).isoformat(),
        }
        self._owner_grants[token] = dict(grant)
        return grant

    def _verify_owner_approval(self, grant: dict) -> bool:
        if not isinstance(grant, dict):
            return False
        token = grant.get("grant_id")
        issued = self._owner_grants.pop(token, None) if isinstance(token, str) else None
        return issued is not None and secrets.compare_digest(
            json.dumps(issued, sort_keys=True), json.dumps(grant, sort_keys=True)
        )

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
        self.control_tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.project_tab, text="Project & Sources")
        self.tabs.add(self.production_tab, text="Production JSON")
        self.tabs.add(self.render_tab, text="Render & Jobs")
        self.tabs.add(self.control_tab, text="Agent Control Center")
        self._build_project_tab()
        self._build_production_tab()
        self._build_render_tab()
        self._build_control_tab()
        ttk.Label(shell, textvariable=self.status, wraplength=1100).pack(fill="x")


    def _build_control_tab(self) -> None:
        actions = ttk.Frame(self.control_tab)
        actions.pack(fill="x", pady=(0, 8))
        ttk.Button(actions, text="Refresh", command=self.refresh_control_center).pack(side="left", padx=3)
        ttk.Button(actions, text="Probe Nemotron", command=self.probe_control_nemotron).pack(side="left", padx=3)
        ttk.Button(actions, text="Import Mission Plan", command=self.import_mission_plan).pack(side="left", padx=3)
        self.dispatch_button = ttk.Button(actions, text="Dispatch Ready Tasks", command=self.dispatch_selected_mission)
        self.dispatch_button.pack(side="left", padx=3)
        ttk.Button(actions, text="Approve", command=lambda: self.review_selected_task("approve")).pack(side="left", padx=3)
        ttk.Button(actions, text="Request Revision", command=lambda: self.review_selected_task("request_revision")).pack(side="left", padx=3)
        ttk.Button(actions, text="Reject", command=lambda: self.review_selected_task("reject")).pack(side="left", padx=3)
        ttk.Button(actions, text="Cancel Task", command=self.cancel_selected_task).pack(side="left", padx=3)
        ttk.Button(actions, text="Mark Stale", command=self.mark_selected_task_stale).pack(side="left", padx=3)
        body = ttk.Panedwindow(self.control_tab, orient="horizontal")
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, padding=4)
        right = ttk.Frame(body, padding=4)
        body.add(left, weight=1)
        body.add(right, weight=2)
        ttk.Label(left, text="Registered agents").pack(anchor="w")
        self.cc_agents = ttk.Treeview(left, columns=("agent", "operations"), show="headings", height=12)
        self.cc_agents.heading("agent", text="Agent")
        self.cc_agents.heading("operations", text="Allowed operations")
        self.cc_agents.column("agent", width=150)
        self.cc_agents.column("operations", width=300)
        self.cc_agents.pack(fill="both", expand=True)
        ttk.Label(left, text="Local asset catalog").pack(anchor="w", pady=(10, 2))
        self.cc_asset_query = tk.StringVar()
        asset_search = ttk.Frame(left)
        asset_search.pack(fill="x")
        ttk.Entry(asset_search, textvariable=self.cc_asset_query).pack(side="left", fill="x", expand=True)
        ttk.Button(asset_search, text="Search", command=self.search_control_assets).pack(side="left", padx=3)
        self.cc_assets = ttk.Treeview(left, columns=("asset_id", "version", "asset", "license", "status"), show="headings", height=8)
        for column, heading, width in (("asset_id", "Asset ID", 110), ("version", "Version", 70),
                                       ("asset", "Asset", 150), ("license", "Licence", 90), ("status", "Status", 80)):
            self.cc_assets.heading(column, text=heading)
            self.cc_assets.column(column, width=width)
        self.cc_assets.pack(fill="both", expand=True)
        asset_actions = ttk.Frame(left)
        asset_actions.pack(fill="x", pady=3)
        ttk.Button(asset_actions, text="Register Metadata", command=self.register_control_asset_metadata).pack(side="left", padx=2)
        ttk.Button(asset_actions, text="3D Preview / Details", command=self.preview_control_asset).pack(side="left", padx=2)
        ttk.Button(asset_actions, text="Stage File", command=lambda: self.stage_control_asset(False)).pack(side="left", padx=2)
        ttk.Button(asset_actions, text="Stage Folder", command=lambda: self.stage_control_asset(True)).pack(side="left", padx=2)
        ttk.Button(asset_actions, text="Install Staged", command=self.install_control_asset).pack(side="left", padx=2)
        ttk.Button(asset_actions, text="Install Starter Library", command=self.install_starter_library).pack(side="left", padx=2)
        ttk.Button(asset_actions, text="Generate Rigged Character", command=self.generate_rigged_starter_character).pack(side="left", padx=2)
        ttk.Label(right, text="Mission Board").pack(anchor="w")
        self.cc_missions = ttk.Treeview(right, columns=("mission", "tasks", "updated"), show="headings", height=7)
        for column, heading, width in (("mission", "Mission", 190), ("tasks", "Tasks", 70), ("updated", "Updated", 230)):
            self.cc_missions.heading(column, text=heading)
            self.cc_missions.column(column, width=width)
        self.cc_missions.pack(fill="x")
        ttk.Label(right, text="Task / Run Monitor").pack(anchor="w", pady=(8, 2))
        self.cc_tasks = ttk.Treeview(right, columns=("task", "state", "agent", "review"), show="headings", height=9)
        for column, heading, width in (("task", "Task", 160), ("state", "State", 90), ("agent", "Agent", 150), ("review", "Review", 110)):
            self.cc_tasks.heading(column, text=heading)
            self.cc_tasks.column(column, width=width)
        self.cc_tasks.pack(fill="both", expand=True)
        ttk.Label(right, text="Patch Review — proposals are not applied here").pack(anchor="w", pady=(8, 2))
        self.cc_patches = tk.Listbox(right, height=4)
        self.cc_patches.pack(fill="x")
        patch_actions = ttk.Frame(right)
        patch_actions.pack(anchor="e", pady=3)
        ttk.Button(patch_actions, text="Inspect", command=self.inspect_control_patch).pack(side="left", padx=2)
        ttk.Button(patch_actions, text="Apply (owner approval)", command=self.apply_control_patch).pack(side="left", padx=2)
        ttk.Button(patch_actions, text="Rollback", command=self.rollback_control_patch).pack(side="left", padx=2)
        self.cc_status = tk.StringVar(value="Open a project to load agent, mission and asset state.")
        ttk.Label(self.control_tab, textvariable=self.cc_status, wraplength=1000).pack(fill="x", pady=(8, 0))

    def refresh_control_center(self) -> None:
        if not self.project:
            self.cc_status.set("Open a project first.")
            return
        try:
            self.control_service = ControlCenterService(self.project.root)
            snapshot = self.control_service.snapshot()
        except (ControlCenterError, OSError, ValueError) as exc:
            self.cc_status.set(str(exc))
            return
        for tree in (self.cc_agents, self.cc_missions, self.cc_tasks, self.cc_assets):
            for item in tree.get_children():
                tree.delete(item)
        self.cc_patches.delete(0, "end")
        for agent in snapshot["agents"]:
            self.cc_agents.insert("", "end", values=(agent["agent_id"], ", ".join(agent["allowed_operations"])))
        for mission in snapshot["missions"]:
            tasks = mission.get("tasks", {})
            self.cc_missions.insert("", "end", iid=mission["mission_id"],
                                    values=(mission["mission_id"], len(tasks), mission.get("updated_at", "")))
            for task_id, task in tasks.items():
                envelope = task.get("envelope", {})
                self.cc_tasks.insert("", "end", iid=mission["mission_id"] + "::" + task_id,
                                     values=(task_id, task.get("state", "unknown"),
                                             envelope.get("assigned_agent_id", ""),
                                             task.get("review", "not_started")))
        for asset in snapshot["assets"]:
            self.cc_assets.insert("", "end", values=(asset["asset_id"], asset["version"], asset["title"],
                                                       asset["license"]["status"], asset["installed_status"]))
        for patch in snapshot["patch_proposals"]:
            self.cc_patches.insert("end", patch)
        inference = "Nemotron configured" if snapshot["network_inference_configured"] else "Nemotron not configured"
        self.cc_status.set(f"Project {snapshot['project_id']} · {len(snapshot['agents'])} agents · "
                           f"{len(snapshot['missions'])} missions · {len(snapshot['assets'])} assets · {inference}")

    def import_mission_plan(self) -> None:
        if not self.project:
            self.cc_status.set("Open a project before importing a mission plan.")
            return
        path = filedialog.askopenfilename(title="Select mission plan JSON", filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            if set(payload) != {"dag", "task_envelopes"}:
                raise ValueError("Mission plan must contain dag and task_envelopes.")
            self.control_service = ControlCenterService(self.project.root)
            self.control_service.create_mission(payload["dag"], payload["task_envelopes"])
            self.refresh_control_center()
            self.cc_status.set("Mission plan validated and persisted. No agent has been dispatched yet.")
        except (OSError, json.JSONDecodeError, ValueError, ControlCenterError) as exc:
            messagebox.showerror("Mission import failed", str(exc))


    def probe_control_nemotron(self) -> None:
        if not self.project:
            self.cc_status.set("Open a project before probing Nemotron.")
            return
        if self._nim_probe_running:
            self.cc_status.set("A Nemotron capability probe is already running.")
            return
        self._nim_probe_running = True
        project_root = self.project.root
        self.cc_status.set("Probing configured NVIDIA NIM model with synthetic prompts only; project files are not uploaded.")
        threading.Thread(target=self._probe_nemotron_worker, args=(project_root,), daemon=True).start()

    def _probe_nemotron_worker(self, project_root: Path) -> None:
        try:
            capabilities = ControlCenterService(project_root).probe_nemotron()
            status = "ready" if (capabilities.get("available") and capabilities.get("structured_output")
                                 and capabilities.get("tool_calling")) else "capability incomplete"
            self.events.put(("control", f"Nemotron probe: {status}. {json.dumps(capabilities, ensure_ascii=False)}"))
        except Exception as exc:
            self.events.put(("control", f"Nemotron probe failed: {exc}"))
        finally:
            self._nim_probe_running = False

    def dispatch_selected_mission(self) -> None:
        if not self.project or not self.cc_missions.selection():
            self.cc_status.set("Select a mission first.")
            return
        mission_id = self.cc_missions.selection()[0]
        if not messagebox.askyesno("Confirm hosted inference",
                "Dispatch ready tasks to the configured NVIDIA NIM endpoint? Task objectives will be sent to the hosted model. No project files will be uploaded automatically."):
            return
        self.dispatch_button.configure(state="disabled")
        self.cc_status.set("Nemotron tasks are running; this view will refresh when the bounded wave completes.")
        threading.Thread(target=self._dispatch_control_mission, args=(mission_id,), daemon=True).start()

    def _dispatch_control_mission(self, mission_id: str) -> None:
        try:
            service = ControlCenterService(self.project.root)
            service.dispatch_ready(mission_id)
            self.events.put(("control", "Nemotron wave completed. Outputs are awaiting owner review."))
        except Exception as exc:
            self.events.put(("control", f"Dispatch blocked or failed: {exc}"))


    def cancel_selected_task(self) -> None:
        if not self.project or not self.cc_missions.selection() or not self.cc_tasks.selection():
            self.cc_status.set("Select a mission and task first.")
            return
        mission_id = self.cc_missions.selection()[0]
        task_id = self.cc_tasks.selection()[0].split("::", 1)[-1]
        if not messagebox.askyesno("Cancel task", f"Cancel queued or review-held task {task_id}?"):
            return
        note = simpledialog.askstring("Cancellation note", "Why is this task being cancelled?") or ""
        if not note.strip():
            self.cc_status.set("A cancellation note is required.")
            return
        try:
            ControlCenterService(self.project.root).cancel_task(
                mission_id, task_id, reviewer_id="project-owner", note=note
            )
            self.refresh_control_center()
        except Exception as exc:
            messagebox.showerror("Task cancellation failed", str(exc))

    def mark_selected_task_stale(self) -> None:
        if not self.project or not self.cc_missions.selection() or not self.cc_tasks.selection():
            self.cc_status.set("Select a mission and task first.")
            return
        mission_id = self.cc_missions.selection()[0]
        task_id = self.cc_tasks.selection()[0].split("::", 1)[-1]
        if not messagebox.askyesno("Invalidate task result", f"Mark approved task {task_id} as stale? Downstream tasks will be blocked."):
            return
        reason = simpledialog.askstring("Stale reason", "What changed in the inputs or project?") or ""
        if not reason.strip():
            self.cc_status.set("A stale reason is required.")
            return
        try:
            ControlCenterService(self.project.root).mark_task_stale(
                mission_id, task_id, reviewer_id="project-owner", reason=reason
            )
            self.refresh_control_center()
        except Exception as exc:
            messagebox.showerror("Stale invalidation failed", str(exc))

    def review_selected_task(self, decision: str) -> None:
        if not self.project or not self.cc_missions.selection() or not self.cc_tasks.selection():
            self.cc_status.set("Select a mission and a task awaiting review.")
            return
        mission_id = self.cc_missions.selection()[0]
        task_id = self.cc_tasks.selection()[0].split("::", 1)[-1]
        if not messagebox.askyesno("Confirm owner decision", f"Record {decision} for task {task_id}?"):
            return
        note = ""
        if decision != "approve":
            note = simpledialog.askstring("Review note", "Explain the requested revision or rejection:") or ""
            if not note.strip():
                self.cc_status.set("A review note is required.")
                return
        try:
            service = ControlCenterService(self.project.root)
            service.decide_task(mission_id, task_id, decision, reviewer_id="project-owner", note=note)
            self.refresh_control_center()
        except Exception as exc:
            messagebox.showerror("Review decision failed", str(exc))

    def inspect_control_patch(self) -> None:
        patch_id = self._selected_patch_id()
        if not self.project or not patch_id:
            return
        try:
            service = ControlCenterService(self.project.root)
            proposal = service.read_patch_proposal(f"{patch_id}.json")
            preview = json.dumps({key: value for key, value in proposal.items() if key != "patch_text"},
                                 ensure_ascii=False, indent=2)
            preview += "\n\n" + proposal.get("patch_text", "")
            window = tk.Toplevel(self)
            window.title(f"Patch review — {patch_id}")
            window.geometry("900x650")
            text_frame = ttk.Frame(window, padding=8)
            text_frame.pack(fill="both", expand=True)
            view = tk.Text(text_frame, wrap="none", font=("Consolas", 10))
            vertical = ttk.Scrollbar(text_frame, orient="vertical", command=view.yview)
            horizontal = ttk.Scrollbar(text_frame, orient="horizontal", command=view.xview)
            view.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
            view.grid(row=0, column=0, sticky="nsew")
            vertical.grid(row=0, column=1, sticky="ns")
            horizontal.grid(row=1, column=0, sticky="ew")
            text_frame.rowconfigure(0, weight=1)
            text_frame.columnconfigure(0, weight=1)
            view.insert("1.0", preview)
            view.configure(state="disabled")
            ttk.Button(window, text="Close review", command=window.destroy).pack(anchor="e", padx=8, pady=8)
            digest = hashlib.sha256(json.dumps(
                proposal, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()
            self._inspected_patch_ids[patch_id] = digest
            self.cc_status.set(f"Patch {patch_id} displayed for full review. Select Apply after inspecting the complete diff.")
        except Exception as exc:
            messagebox.showerror("Patch review failed", str(exc))





    def register_control_asset_metadata(self) -> None:
        if not self.project:
            self.cc_status.set("Open a project before registering asset metadata.")
            return
        path = filedialog.askopenfilename(title="Select local asset metadata JSON",
                                          filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            service = ControlCenterService(self.project.root)
            metadata = service.register_asset_metadata(Path(path))
            self.refresh_control_center()
            self.cc_status.set(f"Asset metadata registered: {metadata['asset_id']} {metadata['version']}")
        except Exception as exc:
            messagebox.showerror("Asset metadata registration failed", str(exc))

    def _selected_asset(self) -> tuple[str, str] | None:
        if not self.cc_assets.selection():
            self.cc_status.set("Select an asset from the local catalog.")
            return None
        values = self.cc_assets.item(self.cc_assets.selection()[0], "values")
        return str(values[0]), str(values[1])

    def preview_control_asset(self) -> None:
        selected = self._selected_asset()
        if not selected or not self.control_service or not self.project:
            return
        try:
            asset = self.control_service.assets.preview(*selected)
            installed_files = [Path(item) for item in asset.get("installed_files", [])]
            if not installed_files:
                messagebox.showinfo("Asset metadata preview", json.dumps(asset, ensure_ascii=False, indent=2))
                return
            blender_path = os.environ.get("BLENDER_PATH") or shutil.which("blender")
            if not blender_path:
                messagebox.showwarning(
                    "Blender executable not found",
                    "This asset is installed and verified. Set BLENDER_PATH or add Blender to PATH to open its 3D preview.",
                )
                return
            preview_file = next((item for item in installed_files if item.is_file()), None)
            if preview_file is None:
                raise ControlCenterError("No installed asset file is available for preview")
            if preview_file.suffix.lower() == ".blend":
                command = [blender_path, "--disable-autoexec", str(preview_file)]
            elif preview_file.suffix.lower() == ".obj":
                import_expression = (
                    "import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); "
                    f"(bpy.ops.wm.obj_import if hasattr(bpy.ops.wm, 'obj_import') else bpy.ops.import_scene.obj)"
                    f"(filepath={json.dumps(str(preview_file))})"
                )
                command = [blender_path, "--disable-autoexec", "--python-expr", import_expression]
            elif preview_file.suffix.lower() in {".glb", ".gltf"}:
                import_expression = (
                    "import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); "
                    f"bpy.ops.import_scene.gltf(filepath={json.dumps(str(preview_file))})"
                )
                command = [blender_path, "--disable-autoexec", "--python-expr", import_expression]
            elif preview_file.suffix.lower() == ".fbx":
                import_expression = (
                    "import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); "
                    f"bpy.ops.import_scene.fbx(filepath={json.dumps(str(preview_file))})"
                )
                command = [blender_path, "--disable-autoexec", "--python-expr", import_expression]
            else:
                messagebox.showinfo("Asset metadata preview", json.dumps(asset, ensure_ascii=False, indent=2))
                return
            subprocess.Popen(command, cwd=str(preview_file.parent))
            self.cc_status.set(f"Opened 3D preview · {asset['title']} · auto-run scripts disabled")
        except Exception as exc:
            messagebox.showerror("Asset preview failed", str(exc))

    def stage_control_asset(self, from_folder: bool) -> None:
        selected = self._selected_asset()
        if not selected or not self.project:
            return
        asset_id, version = selected
        source = filedialog.askdirectory(title="Select asset package folder") if from_folder else filedialog.askopenfilename(
            title="Select asset file or ZIP package", filetypes=[("Asset packages", "*.zip *.blend *.glb *.gltf *.fbx *.obj"), ("All files", "*.*")]
        )
        if not source:
            return
        if not messagebox.askyesno("Owner approval required",
                f"Stage {asset_id} {version} into quarantine? The package will be checksum-verified and will not be active until separately installed."):
            return
        try:
            approval = self._issue_owner_approval("asset.stage", f"{asset_id}:{version}")
            service = ControlCenterService(self.project.root, approval_verifier=self._verify_owner_approval)
            result = service.stage_asset(asset_id, version, Path(source), approval=approval)
            self.refresh_control_center()
            self.cc_status.set(f"Asset {asset_id} staged in quarantine: {result['quarantine_path']}")
        except Exception as exc:
            messagebox.showerror("Asset staging failed", str(exc))

    def install_control_asset(self) -> None:
        selected = self._selected_asset()
        if not selected or not self.project:
            return
        asset_id, version = selected
        if not messagebox.askyesno("Owner approval required",
                f"Install the verified quarantined version of {asset_id} {version} into this project?"):
            return
        try:
            approval = self._issue_owner_approval("asset.install", f"{asset_id}:{version}")
            service = ControlCenterService(self.project.root, approval_verifier=self._verify_owner_approval)
            result = service.install_staged_asset(asset_id, version, approval=approval)
            self.refresh_control_center()
            self.cc_status.set(f"Asset {asset_id} installed at {result['relative_path']}")
        except Exception as exc:
            messagebox.showerror("Asset installation failed", str(exc))

    def install_starter_library(self) -> None:
        """Install the bundled original CC0 meshes without network downloads."""
        if not self.project:
            self.cc_status.set("Open a project before installing the starter library.")
            return
        starter_root = Path(__file__).resolve().parents[1] / "assets" / "starter_library"
        metadata_paths = sorted((starter_root / "metadata").glob("*.json"))
        if not metadata_paths:
            messagebox.showerror("Starter library unavailable", "Bundled starter asset metadata is missing.")
            return
        if not messagebox.askyesno(
            "Install original CC0 starter assets",
            "Install the four bundled, original CC0 OBJ meshes (tree, crate, rock and house) into this project? "
            "No network download is used. Each asset will be checksum-verified, staged and installed.",
        ):
            return
        installed: list[str] = []
        skipped: list[str] = []
        try:
            service = ControlCenterService(self.project.root, approval_verifier=self._verify_owner_approval)
            existing = {
                (item["asset_id"], item["version"]): item
                for item in service.assets.search()
            }
            for metadata_path in metadata_paths:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                asset_id, version = metadata["asset_id"], metadata["version"]
                current = existing.get((asset_id, version))
                if current and current.get("installed_status") == "installed":
                    skipped.append(asset_id)
                    continue
                if not current:
                    service.register_asset_metadata(metadata_path)
                    current_status = "catalogued"
                else:
                    current_status = current.get("installed_status", "catalogued")
                source_path = starter_root / "files" / asset_id
                if current_status == "catalogued":
                    approval = self._issue_owner_approval("asset.stage", f"{asset_id}:{version}")
                    service.stage_asset(asset_id, version, source_path, approval=approval)
                    current_status = "staged"
                if current_status == "staged":
                    approval = self._issue_owner_approval("asset.install", f"{asset_id}:{version}")
                    service.install_staged_asset(asset_id, version, approval=approval)
                    installed.append(asset_id)
                elif current_status != "installed":
                    raise ControlCenterError(
                        f"Starter asset {asset_id} is in unsupported state {current_status!r}"
                    )
            self.refresh_control_center()
            self.cc_status.set(
                f"Starter library ready · installed {len(installed)} · already installed {len(skipped)}"
            )
        except Exception as exc:
            self.refresh_control_center()
            messagebox.showerror(
                "Starter library installation incomplete",
                f"Installed in this pass: {', '.join(installed) or 'none'}\n"
                f"Already installed: {', '.join(skipped) or 'none'}\n\n{exc}",
            )

    def generate_rigged_starter_character(self) -> None:
        """Generate and install the bundled CC0 humanoid rig using local Blender."""
        if not self.project:
            self.cc_status.set("Open a project before generating the rigged character.")
            return
        blender_path = os.environ.get("BLENDER_PATH") or shutil.which("blender")
        if not blender_path:
            messagebox.showwarning(
                "Blender executable not found",
                "Set BLENDER_PATH or add Blender to PATH before generating the rigged starter character.",
            )
            return
        if not messagebox.askyesno(
            "Generate rigged CC0 starter character",
            "Use the installed local Blender executable to generate an original weighted humanoid rig "
            "with a short walk-cycle action, then checksum-verify and install the resulting .blend asset?",
        ):
            return
        generator = Path(__file__).resolve().parents[1] / "assets" / "starter_library" / "rigged_humanoid_generator.py"
        if not generator.is_file():
            messagebox.showerror("Rig generator unavailable", f"Missing bundled generator: {generator}")
            return
        try:
            with tempfile.TemporaryDirectory(prefix="cinematic-rigged-starter-") as temp_dir:
                temp_root = Path(temp_dir)
                source_dir = temp_root / "source"
                source_dir.mkdir()
                blend_file = source_dir / "starter-rigged-humanoid.blend"
                report_file = temp_root / "rig-report.json"
                generated = subprocess.run(
                    [blender_path, "--background", "--disable-autoexec", "--python", str(generator),
                     "--", str(blend_file), str(report_file)],
                    capture_output=True, text=True, timeout=600, check=False,
                )
                if generated.returncode != 0 or not blend_file.is_file() or not report_file.is_file():
                    raise ControlCenterError(
                        "Blender rig generation failed:\\n" + generated.stdout[-3000:] + "\\n" + generated.stderr[-3000:]
                    )
                report = json.loads(report_file.read_text(encoding="utf-8"))
                if report.get("status") != "PASS" or int(report.get("bone_count", 0)) < 12 or not report.get("animation_action"):
                    raise ControlCenterError("Generated rig did not meet the minimum bone/animation contract")
                digest = hashlib.sha256(blend_file.read_bytes()).hexdigest()
                metadata = {
                    "asset_id": "starter-rigged-humanoid",
                    "version": "1.0.0",
                    "category": "character",
                    "title": "Rigged Humanoid Starter",
                    "creator": "Cinematic JSON Blender Studio project contributors",
                    "source_url": "https://github.com/koenbroto25/cinematic-json-blender-studio/blob/main/cinematic_studio/assets/starter_library/rigged_humanoid_generator.py",
                    "license": {
                        "status": "verified",
                        "identifier": "CC0-1.0",
                        "url": "https://creativecommons.org/publicdomain/zero/1.0/",
                        "evidence_ref": "starter_library/LICENSE.md",
                        "attribution_text": "No attribution required; CC0 1.0.",
                    },
                    "files": [{
                        "filename": blend_file.name,
                        "format": "blend",
                        "size_bytes": blend_file.stat().st_size,
                        "sha256": digest,
                    }],
                    "blender_compatibility": {
                        "minimum_version": "3.0",
                        "maximum_version": None,
                        "tested_versions": [],
                    },
                    "dependencies": [],
                    "tags": ["starter", "character", "rigged", "walk-cycle", "humanoid"],
                    "installed_status": "catalogued",
                }
                metadata_path = temp_root / "metadata.json"
                metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
                service = ControlCenterService(self.project.root, approval_verifier=self._verify_owner_approval)
                current = next((item for item in service.assets.search()
                                if item["asset_id"] == metadata["asset_id"] and item["version"] == metadata["version"]), None)
                if current and current.get("installed_status") == "installed":
                    self.refresh_control_center()
                    self.cc_status.set("Rigged humanoid starter is already installed.")
                    return
                if not current:
                    service.register_asset_metadata(metadata_path)
                    status = "catalogued"
                else:
                    status = current.get("installed_status", "catalogued")
                if status == "catalogued":
                    approval = self._issue_owner_approval("asset.stage", "starter-rigged-humanoid:1.0.0")
                    service.stage_asset("starter-rigged-humanoid", "1.0.0", source_dir, approval=approval)
                    status = "staged"
                if status == "staged":
                    approval = self._issue_owner_approval("asset.install", "starter-rigged-humanoid:1.0.0")
                    service.install_staged_asset("starter-rigged-humanoid", "1.0.0", approval=approval)
                elif status != "installed":
                    raise ControlCenterError(f"Rigged starter asset has unsupported state {status!r}")
                self.refresh_control_center()
                self.cc_status.set(
                    f"Rigged character installed · {report['bone_count']} bones · {report['animation_action']}"
                )
        except Exception as exc:
            messagebox.showerror("Rigged character generation failed", str(exc))

    def _selected_patch_id(self) -> str | None:
        if not self.cc_patches.curselection():
            self.cc_status.set("Select a patch proposal first.")
            return None
        return self.cc_patches.get(self.cc_patches.curselection()[0]).removesuffix(".json")

    def apply_control_patch(self) -> None:
        patch_id = self._selected_patch_id()
        if not patch_id or not self.project:
            return
        try:
            service = ControlCenterService(self.project.root, approval_verifier=self._verify_owner_approval)
            proposal = service.read_patch_proposal(f"{patch_id}.json")
            digest = hashlib.sha256(json.dumps(
                proposal, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()
            if self._inspected_patch_ids.get(patch_id) != digest:
                self.inspect_control_patch()
                self.cc_status.set("Review the complete current patch diff first, then select Apply again.")
                return
            self._inspected_patch_ids.pop(patch_id, None)
            artifact = proposal["artifact"]
            file_record = artifact["files"][0]
            prompt = (
                f"Apply patch {patch_id} to {file_record['path']}?\n"
                f"Before SHA-256: {file_record['before_sha256']}\n"
                f"After SHA-256:  {file_record['after_sha256']}\n"
                f"Diff SHA-256:   {artifact['diff_sha256']}\n"
                "A rollback copy will be retained. The target file will be changed."
            )
            if not messagebox.askyesno("Owner approval required", prompt):
                return
            approval = self._issue_owner_approval("patch.apply", patch_id)
            service.apply_patch(patch_id, approval=approval)
            self.refresh_control_center()
            self.cc_status.set(f"Patch {patch_id} applied. Rollback is available.")
        except Exception as exc:
            messagebox.showerror("Patch apply failed", str(exc))

    def rollback_control_patch(self) -> None:
        patch_id = self._selected_patch_id()
        if not patch_id or not self.project:
            return
        try:
            service = ControlCenterService(self.project.root, approval_verifier=self._verify_owner_approval)
            proposal = service.read_patch_proposal(f"{patch_id}.json")
            file_record = proposal["artifact"]["files"][0]
            prompt = (
                f"Roll back patch {patch_id} on {file_record['path']}?\n"
                f"The current file must still match SHA-256 {file_record['after_sha256']}.\n"
                "The original verified file will be restored."
            )
            if not messagebox.askyesno("Owner approval required", prompt):
                return
            approval = self._issue_owner_approval("patch.rollback", patch_id)
            service.rollback_patch(patch_id, approval=approval)
            self.refresh_control_center()
            self.cc_status.set(f"Patch {patch_id} rolled back.")
        except Exception as exc:
            messagebox.showerror("Patch rollback failed", str(exc))

    def search_control_assets(self) -> None:
        self.refresh_control_center()
        query = self.cc_asset_query.get().strip()
        if not self.control_service:
            return
        for item in self.cc_assets.get_children():
            self.cc_assets.delete(item)
        for asset in self.control_service.assets.search(query):
            self.cc_assets.insert("", "end", values=(asset["asset_id"], asset["version"], asset["title"],
                                                       asset["license"]["status"], asset["installed_status"]))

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
            messagebox.showinfo("Prompt ready", f"Prompt saved to:\n{output}\n\nOpen this file in Kilo Code/VS Code and run the prompt manually.")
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
                self.log.insert("end", result.stdout + "\n")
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
            self.log.insert("end", result.stdout + "\n")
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
                elif kind == "control":
                    self.dispatch_button.configure(state="normal")
                    self.cc_status.set(value)
                    self.refresh_control_center()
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
