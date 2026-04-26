# main_gui_base_walls.py
"""
GUI for base box + wall extrusions in sequential order.

Workflow:
1. BASE IMAGE: Upload & process → creates base slab/box
2. WALL IMAGES: Upload & process multiple wall images → creates walls ON TOP of base
3. CATIA executes: BASE FIRST, then WALLS (single file)

The key difference:
- Base is processed completely and executed to set Z origin
- Wall geometries are positioned ABOVE the base Z height
- All walls reference the same base for wall height alignment
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from nodes import (
    corner_node,
    user_input_node,
    scaling_node,
    dependency_node,
    catia_node,
)


class BaseWallsCatiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Base Box + Walls (Sequential → Single CATIA)")

        # BASE state
        self.state_base = {}
        self.base_processed = False

        # WALLS states (support up to 4 wall images)
        self.state_walls = [{}, {}, {}, {}]
        self.walls_processed = [False, False, False, False]

        self.image_tk_base = None
        self.image_tk_walls = [None, None, None, None]

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.grid(row=0, column=0, sticky="nsew")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # ===== BASE SECTION =====
        base_frame = ttk.LabelFrame(frm, text="STEP 1: BASE BOX (Foundation/Slab)")
        base_frame.grid(row=0, column=0, sticky="ew", pady=5)
        base_frame.columnconfigure(0, weight=1)

        self.base_path_var = tk.StringVar()
        ttk.Entry(base_frame, textvariable=self.base_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(base_frame, text="Browse...", command=lambda: self.browse_image("base")).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(base_frame, text="Run A: Detect Corners (BASE)", command=lambda: self.run_A("base")).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview BASE
        base_preview_frame = ttk.LabelFrame(frm, text="Preview (BASE)")
        base_preview_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(1, weight=1)

        self.preview_label_base = ttk.Label(base_preview_frame)
        self.preview_label_base.pack(fill="both", expand=True)

        # ===== WALLS SECTION =====
        walls_frame = ttk.LabelFrame(frm, text="STEP 2: WALL IMAGES (Up to 4 walls)")
        walls_frame.grid(row=2, column=0, sticky="ew", pady=5)
        walls_frame.columnconfigure(0, weight=1)

        self.wall_path_vars = []
        self.wall_preview_labels = []
        self.wall_detect_buttons = []

        # Create 4 wall upload sections in a grid
        wall_row = 0
        for wall_idx in range(4):
            wall_label = ttk.Label(walls_frame, text=f"Wall {wall_idx + 1}:")
            wall_label.grid(row=wall_row, column=0, sticky="e", padx=5, pady=3)

            wall_path_var = tk.StringVar()
            self.wall_path_vars.append(wall_path_var)

            ttk.Entry(walls_frame, textvariable=wall_path_var, width=45).grid(
                row=wall_row, column=1, padx=5, pady=3, sticky="ew"
            )
            ttk.Button(
                walls_frame,
                text="Browse...",
                command=lambda idx=wall_idx: self.browse_image(f"wall_{idx}"),
            ).grid(row=wall_row, column=2, padx=5, pady=3)

            ttk.Button(
                walls_frame,
                text=f"Detect (Wall {wall_idx + 1})",
                command=lambda idx=wall_idx: self.run_A(f"wall_{idx}"),
            ).grid(row=wall_row, column=3, padx=5, pady=3)

            wall_row += 1

        walls_frame.columnconfigure(1, weight=1)

        # ===== PARAMETERS SECTION =====
        params_frame = ttk.LabelFrame(frm, text="Parameters")
        params_frame.grid(row=3, column=0, sticky="ew", pady=5)

        for c in range(6):
            params_frame.columnconfigure(c, weight=1)

        # BASE params
        ttk.Label(params_frame, text="--- BASE SLAB ---").grid(row=0, column=0, columnspan=6, sticky="w", padx=5)

        self.base_shape_id_var = tk.StringVar(value="1")
        self.base_corner1_var = tk.StringVar(value="1")
        self.base_corner2_var = tk.StringVar(value="2")
        self.base_real_len_var = tk.StringVar(value="3000.0")
        self.base_real_wid_var = tk.StringVar(value="2000.0")
        self.base_pad_var = tk.StringVar(value="100.0")

        row = 1
        ttk.Label(params_frame, text="Ref Shape ID:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_shape_id_var, width=6).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 1 #:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_corner1_var, width=6).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 2 #:").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_corner2_var, width=6).grid(row=row, column=5, sticky="w", padx=5)

        row += 1
        ttk.Label(params_frame, text="Real Length (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_real_len_var, width=10).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Real Width (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_real_wid_var, width=10).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Base Thickness (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.base_pad_var, width=10).grid(row=row, column=5, sticky="w", padx=5)

        # WALL params
        ttk.Label(params_frame, text="--- WALLS ---").grid(row=row + 1, column=0, columnspan=6, sticky="w", padx=5, pady=(10, 0))

        self.wall_h_var = tk.StringVar(value="2800.0")
        self.wall_t_var = tk.StringVar(value="200.0")
        self.window_w_var = tk.StringVar(value="400.0")
        self.window_h_var = tk.StringVar(value="300.0")

        row += 2
        ttk.Label(params_frame, text="Wall Height (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_h_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Wall Thickness (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_t_var, width=12).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Window Width (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_w_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        row += 1
        ttk.Label(params_frame, text="Window Height (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_h_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        # CATIA/Library params
        self.wall_lib_var = tk.StringVar(value=r"\\filur03.it.liu.se\students\sajsa592\Downloads\67\WallLibrary.CATPart")
        self.wall_pc_var = tk.StringVar(value="PC_WALL")

        row += 1
        ttk.Label(params_frame, text="PC Name:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_pc_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="WallLibrary.CATPart:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_lib_var, width=40).grid(row=row, column=3, columnspan=2, sticky="ew", padx=5)
        ttk.Button(params_frame, text="Browse...", command=self.browse_wall_library).grid(row=row, column=5, padx=5, pady=2)

        # ===== EXECUTION SECTION =====
        exec_frame = ttk.LabelFrame(frm, text="Execution (BASE → WALLS → CATIA)")
        exec_frame.grid(row=4, column=0, sticky="ew", pady=5)

        for c in range(4):
            exec_frame.columnconfigure(c, weight=1)

        ttk.Button(
            exec_frame,
            text="Process BASE (A–E)",
            command=self.process_base,
        ).grid(row=0, column=0, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Process WALLS (A–D)",
            command=self.process_walls,
        ).grid(row=0, column=1, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Execute: BASE then WALLS",
            command=self.execute_base_then_walls,
        ).grid(row=0, column=2, columnspan=2, padx=5, pady=6, sticky="ew")

        # ===== LOG SECTION =====
        log_frame = ttk.LabelFrame(frm, text="Log / Output")
        log_frame.grid(row=5, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(5, weight=1)

        self.log_text = tk.Text(log_frame, height=12)
        self.log_text.pack(fill="both", expand=True)

    # ---------- Helpers ----------
    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self, img_type: str):
        filetypes = [("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title=f"Select {img_type.upper()} image", filetypes=filetypes)
        if path:
            if img_type == "base":
                self.base_path_var.set(path)
                self.log(f"[BASE] Selected: {path}")
            else:
                wall_idx = int(img_type.split("_")[1])
                self.wall_path_vars[wall_idx].set(path)
                self.log(f"[WALL {wall_idx + 1}] Selected: {path}")

    def browse_wall_library(self):
        filetypes = [("CATIA Part", "*.CATPart"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select WallLibrary.CATPart", filetypes=filetypes)
        if path:
            self.wall_lib_var.set(path)
            self.log(f"Selected wall library: {path}")

    def run_A(self, img_type: str):
        """Detect corners for BASE or a WALL image."""
        if img_type == "base":
            path = self.base_path_var.get()
            if not path:
                messagebox.showwarning("No image", "Please select BASE image first.")
                return
            state = self.state_base
            label = "[BASE]"
        else:
            wall_idx = int(img_type.split("_")[1])
            path = self.wall_path_vars[wall_idx].get()
            if not path:
                messagebox.showwarning("No image", f"Please select WALL {wall_idx + 1} image first.")
                return
            state = self.state_walls[wall_idx]
            label = f"[WALL {wall_idx + 1}]"

        try:
            state["image_path"] = path
            state = corner_node(state)

            if state.get("status") != "corners_detected":
                raise RuntimeError(state.get("error", "Unknown error in Node A"))

            self.log(
                f"{label} Node A done: {len(state.get('shapes_px', []))} shapes, "
                f"{state.get('total_corners', 0)} corners."
            )

            annotated = state.get("annotated_image_path")
            if annotated and os.path.isfile(annotated):
                if img_type == "base":
                    self.state_base = state
                    self.show_preview_image(annotated, "base")
                else:
                    self.state_walls[wall_idx] = state
                    self.show_preview_image(annotated, f"wall_{wall_idx}")
            else:
                self.log(f"{label} No annotated image to preview.")

        except Exception as e:
            messagebox.showerror(f"Node A failed ({img_type.upper()})", str(e))
            self.log(f"{label} Error in Node A: {e}")

    def show_preview_image(self, path: str, img_type: str):
        img = Image.open(path)
        max_size = (400, 300)
        img.thumbnail(max_size, Image.LANCZOS)
        image_tk = ImageTk.PhotoImage(img)

        if img_type == "base":
            self.image_tk_base = image_tk
            self.preview_label_base.configure(image=self.image_tk_base)
        else:
            wall_idx = int(img_type.split("_")[1])
            self.image_tk_walls[wall_idx] = image_tk
            # Note: preview labels for walls would need to be added to UI if desired

    def process_base(self):
        """Process BASE through full A–E pipeline."""
        if not self.state_base.get("image_path"):
            messagebox.showwarning("Not ready", "Please run Node A on BASE image first.")
            return

        try:
            state = self.state_base

            # Inject BASE-specific params
            state["ui_shape_id"] = self.base_shape_id_var.get()
            state["ui_corner1"] = self.base_corner1_var.get()
            state["ui_corner2"] = self.base_corner2_var.get()
            state["ui_real_length_mm"] = self.base_real_len_var.get()
            state["ui_real_width_mm"] = self.base_real_wid_var.get()
            state["ui_pad_length_mm"] = self.base_pad_var.get()
            state["wall_height_mm"] = "0"  # Base has no walls
            state["wall_thickness_mm"] = "0"
            state["wall_library_path"] = self.wall_lib_var.get()
            state["wall_pc_name"] = self.wall_pc_var.get()
            state["window_width_mm"] = "0"
            state["window_height_mm"] = "0"
            state["user_instruction_text"] = ""

            self.log("[BASE] Starting A–E pipeline...")

            # B: user input
            state = user_input_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node B error"))
            self.log("[BASE] Node B done: user input parsed.")

            # C: scaling
            state = scaling_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node C error"))
            if "scale_mm_per_px" in state:
                self.log(f"[BASE] Node C done: scale = {state.get('scale_mm_per_px', 0):.6f} mm/px.")
            else:
                sx = state.get("scale_sx_mm_per_px", 0)
                sy = state.get("scale_sy_mm_per_px", 0)
                self.log(f"[BASE] Node C done: sx = {sx:.6f} mm/px, sy = {sy:.6f} mm/px.")

            # D: dependency
            state = dependency_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node D error"))
            self.log("[BASE] Node D done: payload ready.")

            # E: CATIA execution (BASE ONLY)
            state = catia_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node E error"))

            self.log(f"[BASE] Node E done! Status = {state.get('status')}")

            log_lines = state.get("catia_log", [])
            if log_lines:
                self.log("[BASE] ----- CATIA LOG START -----")
                for line in log_lines:
                    self.log(line)
                self.log("[BASE] ----- CATIA LOG END -----")

            self.state_base = state
            self.base_processed = True

            messagebox.showinfo("BASE complete", "Base box created in CATIA!")

        except Exception as e:
            messagebox.showerror("BASE processing failed", str(e))
            self.log(f"[BASE] Error: {e}")

    def process_walls(self):
        """Process WALL images through A–D pipeline (ready for final E)."""
        walls_to_process = []
        for idx in range(4):
            if self.wall_path_vars[idx].get():
                walls_to_process.append(idx)

        if not walls_to_process:
            messagebox.showwarning("Not ready", "Please select at least one WALL image.")
            return

        try:
            for wall_idx in walls_to_process:
                state = self.state_walls[wall_idx]

                if not state.get("image_path"):
                    self.log(f"[WALL {wall_idx + 1}] Skipping (Node A not run).")
                    continue

                # Inject WALL-specific params (all walls use same params)
                state["ui_shape_id"] = self.base_shape_id_var.get()
                state["ui_corner1"] = self.base_corner1_var.get()
                state["ui_corner2"] = self.base_corner2_var.get()
                state["ui_real_length_mm"] = self.base_real_len_var.get()
                state["ui_real_width_mm"] = self.base_real_wid_var.get()
                state["ui_pad_length_mm"] = "20.0"  # Walls have minimal pad
                state["wall_height_mm"] = self.wall_h_var.get()
                state["wall_thickness_mm"] = self.wall_t_var.get()
                state["wall_library_path"] = self.wall_lib_var.get()
                state["wall_pc_name"] = self.wall_pc_var.get()
                state["window_width_mm"] = self.window_w_var.get()
                state["window_height_mm"] = self.window_h_var.get()
                state["user_instruction_text"] = ""

                self.log(f"[WALL {wall_idx + 1}] Starting A–D pipeline...")

                # B: user input
                state = user_input_node(state)
                if state.get("status") == "error":
                    raise RuntimeError(state.get("error", "Node B error"))
                self.log(f"[WALL {wall_idx + 1}] Node B done.")

                # C: scaling
                state = scaling_node(state)
                if state.get("status") == "error":
                    raise RuntimeError(state.get("error", "Node C error"))
                self.log(f"[WALL {wall_idx + 1}] Node C done.")

                # D: dependency
                state = dependency_node(state)
                if state.get("status") == "error":
                    raise RuntimeError(state.get("error", "Node D error"))
                self.log(f"[WALL {wall_idx + 1}] Node D done: payload ready.")

                self.state_walls[wall_idx] = state
                self.walls_processed[wall_idx] = True

            messagebox.showinfo("WALLS ready", "All walls processed A–D. Ready for final CATIA execution!")

        except Exception as e:
            messagebox.showerror("WALLS processing failed", str(e))
            self.log(f"Error processing walls: {e}")

    def execute_base_then_walls(self):
        """Execute CATIA: BASE first, then WALLS (merged in single file)."""
        if not self.base_processed:
            messagebox.showwarning("Not ready", "Please process BASE first (click 'Process BASE').")
            return

        walls_to_combine = [idx for idx in range(4) if self.walls_processed[idx]]

        if not walls_to_combine:
            self.log("No walls to combine. BASE already executed separately.")
            messagebox.showinfo("Complete", "Only base was created. Add walls and process for full model.")
            return

        try:
            self.log("=" * 70)
            self.log("COMBINING BASE + WALLS AND EXECUTING IN CATIA...")
            self.log("=" * 70)

            # Start with BASE state
            combined_state = self.state_base.copy()

            # Get BASE shapes and Z height (base thickness)
            base_shapes = combined_state.get("shapes_mm", [])
            base_z_height = float(combined_state.get("ui_pad_length_mm", 100.0))

            self.log(f"Base Z height: {base_z_height} mm")

            # Merge WALL shapes
            all_shapes = base_shapes.copy()
            max_shape_id = max([s.get("shape_id", 0) for s in base_shapes], default=0)

            for wall_idx in walls_to_combine:
                wall_state = self.state_walls[wall_idx]
                wall_shapes = wall_state.get("shapes_mm", [])

                # Offset wall shape IDs
                for shape in wall_shapes:
                    shape["shape_id"] = int(shape.get("shape_id", 0)) + max_shape_id
                    # Note: Could also offset Z coordinates here if needed for multi-level walls
                    # shape["corners"] = offset_z_coords(shape["corners"], base_z_height)

                all_shapes.extend(wall_shapes)
                max_shape_id += len(wall_shapes)

                self.log(f"[WALL {wall_idx + 1}] Added {len(wall_shapes)} shapes (offset IDs)")

            combined_state["shapes_mm"] = all_shapes
            self.log(f"Total shapes: {len(all_shapes)} (base + walls)")

            # Execute CATIA E with combined payload
            self.log("Executing CATIA Node E with merged geometry...")
            combined_state = catia_node(combined_state)

            if combined_state.get("status") == "error":
                raise RuntimeError(combined_state.get("error", "Node E error"))

            self.log(f"✓ CATIA execution complete! Status = {combined_state.get('status')}")

            log_lines = combined_state.get("catia_log", [])
            if log_lines:
                self.log("----- CATIA LOG START -----")
                for line in log_lines:
                    self.log(line)
                self.log("----- CATIA LOG END -----")

            messagebox.showinfo(
                "Success!",
                f"BASE box + {len(walls_to_combine)} WALLS combined in single CATIA file!\nStatus: {combined_state.get('status')}"
            )

        except Exception as e:
            messagebox.showerror("Execution failed", str(e))
            self.log(f"Error during execution: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = BaseWallsCatiaApp(root)
    root.mainloop()
