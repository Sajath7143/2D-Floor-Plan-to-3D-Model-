# main_gui_dual.py
"""
Enhanced GUI for dual-image extrusion and single CATIA file generation.
Supports 2 independent images → 2 independent slabs + walls → 1 combined CATIA file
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


class DualCornerToCatiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Dual 2D → 3D (Two Images → One CATIA File)")

        # Separate state for each image
        self.state_img1 = {}
        self.state_img2 = {}
        
        # Track which images have been processed
        self.img1_processed = False
        self.img2_processed = False

        self.image_tk_1 = None
        self.image_tk_2 = None

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.grid(row=0, column=0, sticky="nsew")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # ===== IMAGE 1 SECTION =====
        img1_frame = ttk.LabelFrame(frm, text="Image 1 (Extrusion A)")
        img1_frame.grid(row=0, column=0, sticky="ew", pady=5)
        img1_frame.columnconfigure(0, weight=1)

        self.img1_path_var = tk.StringVar()
        ttk.Entry(img1_frame, textvariable=self.img1_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(img1_frame, text="Browse...", command=lambda: self.browse_image(1)).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(img1_frame, text="Run A: Detect Corners (Img1)", command=lambda: self.run_A(1)).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview 1
        preview1_frame = ttk.LabelFrame(frm, text="Preview (Image 1)")
        preview1_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(1, weight=1)

        self.preview_label_1 = ttk.Label(preview1_frame)
        self.preview_label_1.pack(fill="both", expand=True)

        # ===== IMAGE 2 SECTION =====
        img2_frame = ttk.LabelFrame(frm, text="Image 2 (Extrusion B)")
        img2_frame.grid(row=2, column=0, sticky="ew", pady=5)
        img2_frame.columnconfigure(0, weight=1)

        self.img2_path_var = tk.StringVar()
        ttk.Entry(img2_frame, textvariable=self.img2_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(img2_frame, text="Browse...", command=lambda: self.browse_image(2)).grid(
            row=0, column=1, padx=5, pady=5
        )
        ttk.Button(img2_frame, text="Run A: Detect Corners (Img2)", command=lambda: self.run_A(2)).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # Preview 2
        preview2_frame = ttk.LabelFrame(frm, text="Preview (Image 2)")
        preview2_frame.grid(row=3, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(3, weight=1)

        self.preview_label_2 = ttk.Label(preview2_frame)
        self.preview_label_2.pack(fill="both", expand=True)

        # ===== PARAMETERS SECTION =====
        params_frame = ttk.LabelFrame(frm, text="Parameters (Applied to Both Images)")
        params_frame.grid(row=4, column=0, sticky="ew", pady=5)

        for c in range(6):
            params_frame.columnconfigure(c, weight=1)

        # Common params
        self.shape_id_var = tk.StringVar(value="1")
        self.corner1_var = tk.StringVar(value="1")
        self.corner2_var = tk.StringVar(value="2")
        self.real_len_var = tk.StringVar(value="1000.0")
        self.real_wid_var = tk.StringVar(value="1000.0")
        self.pad_len_var = tk.StringVar(value="20.0")
        self.wall_h_var = tk.StringVar(value="2800.0")
        self.wall_t_var = tk.StringVar(value="200.0")
        self.window_w_var = tk.StringVar(value="400.0")
        self.window_h_var = tk.StringVar(value="300.0")
        self.wall_lib_var = tk.StringVar(value=r"\\filur03.it.liu.se\students\sajsa592\Downloads\67\WallLibrary.CATPart")
        self.wall_pc_var = tk.StringVar(value="PC_WALL")
        self.instr_var = tk.StringVar(value="(optional)")

        # Row 0: ref shape + corners
        row = 0
        ttk.Label(params_frame, text="Ref Shape ID:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.shape_id_var, width=6).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 1 #:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.corner1_var, width=6).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 2 #:").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.corner2_var, width=6).grid(row=row, column=5, sticky="w", padx=5)

        # Row 1: length / width / pad
        row += 1
        ttk.Label(params_frame, text="Real Length (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.real_len_var, width=10).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Real Width (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.real_wid_var, width=10).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Slab Pad (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.pad_len_var, width=10).grid(row=row, column=5, sticky="w", padx=5)

        # Row 2: wall params
        row += 1
        ttk.Label(params_frame, text="Wall Height (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_h_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Wall Thickness (mm):").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_t_var, width=12).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Window Width (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_w_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        row += 1
        ttk.Label(params_frame, text="Window Height (mm):").grid(row=row, column=4, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.window_h_var, width=12).grid(row=row, column=5, sticky="w", padx=5)

        # Row 3: PC + library
        row += 1
        ttk.Label(params_frame, text="PC Name:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_pc_var, width=12).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="WallLibrary.CATPart:").grid(row=row, column=2, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.wall_lib_var, width=40).grid(row=row, column=3, columnspan=2, sticky="ew", padx=5)
        ttk.Button(params_frame, text="Browse...", command=self.browse_wall_library).grid(row=row, column=5, padx=5, pady=2)

        # ===== EXECUTION SECTION =====
        exec_frame = ttk.LabelFrame(frm, text="Execution Control")
        exec_frame.grid(row=5, column=0, sticky="ew", pady=5)
        exec_frame.columnconfigure(0, weight=1)
        exec_frame.columnconfigure(1, weight=1)

        ttk.Button(
            exec_frame,
            text="Process Image 1 (B–E)",
            command=lambda: self.run_B_to_E(1),
        ).grid(row=0, column=0, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Process Image 2 (B–E)",
            command=lambda: self.run_B_to_E(2),
        ).grid(row=0, column=1, padx=5, pady=6, sticky="ew")

        ttk.Button(
            exec_frame,
            text="Combine Both → Single CATIA File",
            command=self.combine_and_execute,
        ).grid(row=1, column=0, columnspan=2, padx=5, pady=6, sticky="ew")

        # Row 4: optional instruction
        row = 2
        ttk.Label(exec_frame, text="LLM instruction:").grid(row=row, column=0, sticky="ne", padx=5, pady=2)
        ttk.Entry(exec_frame, textvariable=self.instr_var, width=80).grid(row=row, column=1, sticky="ew", padx=5, pady=2)

        # ===== LOG SECTION =====
        log_frame = ttk.LabelFrame(frm, text="Log / Output")
        log_frame.grid(row=6, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(6, weight=1)

        self.log_text = tk.Text(log_frame, height=12)
        self.log_text.pack(fill="both", expand=True)

    # ---------- Helpers ----------
    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self, img_num: int):
        filetypes = [("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title=f"Select Image {img_num}", filetypes=filetypes)
        if path:
            if img_num == 1:
                self.img1_path_var.set(path)
                self.log(f"[IMG1] Selected: {path}")
            else:
                self.img2_path_var.set(path)
                self.log(f"[IMG2] Selected: {path}")

    def browse_wall_library(self):
        filetypes = [("CATIA Part", "*.CATPart"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select WallLibrary.CATPart", filetypes=filetypes)
        if path:
            self.wall_lib_var.set(path)
            self.log(f"Selected wall library: {path}")

    def run_A(self, img_num: int):
        """Detect corners for a single image."""
        if img_num == 1:
            path = self.img1_path_var.get()
            if not path:
                messagebox.showwarning("No image", "Please select Image 1 first.")
                return
            state = self.state_img1
        else:
            path = self.img2_path_var.get()
            if not path:
                messagebox.showwarning("No image", "Please select Image 2 first.")
                return
            state = self.state_img2

        try:
            state["image_path"] = path
            state = corner_node(state)

            if state.get("status") != "corners_detected":
                raise RuntimeError(state.get("error", "Unknown error in Node A"))

            self.log(
                f"[IMG{img_num}] Node A done: {len(state.get('shapes_px', []))} shapes, "
                f"{state.get('total_corners', 0)} corners."
            )

            annotated = state.get("annotated_image_path")
            if annotated and os.path.isfile(annotated):
                if img_num == 1:
                    self.state_img1 = state
                    self.show_preview_image(annotated, 1)
                else:
                    self.state_img2 = state
                    self.show_preview_image(annotated, 2)
            else:
                self.log(f"[IMG{img_num}] No annotated image to preview.")

        except Exception as e:
            messagebox.showerror(f"Node A failed (Image {img_num})", str(e))
            self.log(f"[IMG{img_num}] Error in Node A: {e}")

    def show_preview_image(self, path: str, img_num: int):
        img = Image.open(path)
        max_size = (400, 300)
        img.thumbnail(max_size, Image.LANCZOS)
        image_tk = ImageTk.PhotoImage(img)
        
        if img_num == 1:
            self.image_tk_1 = image_tk
            self.preview_label_1.configure(image=self.image_tk_1)
        else:
            self.image_tk_2 = image_tk
            self.preview_label_2.configure(image=self.image_tk_2)

    def run_B_to_E(self, img_num: int):
        """Process a single image through B–E pipeline (without combining)."""
        if img_num == 1:
            state = self.state_img1
        else:
            state = self.state_img2

        # Inject UI parameters
        state["ui_shape_id"] = self.shape_id_var.get()
        state["ui_corner1"] = self.corner1_var.get()
        state["ui_corner2"] = self.corner2_var.get()
        state["ui_real_length_mm"] = self.real_len_var.get()
        state["ui_real_width_mm"] = self.real_wid_var.get()
        state["ui_pad_length_mm"] = self.pad_len_var.get()
        state["wall_height_mm"] = self.wall_h_var.get()
        state["wall_thickness_mm"] = self.wall_t_var.get()
        state["wall_library_path"] = self.wall_lib_var.get()
        state["wall_pc_name"] = self.wall_pc_var.get()
        state["window_width_mm"] = self.window_w_var.get()
        state["window_height_mm"] = self.window_h_var.get()
        state["user_instruction_text"] = self.instr_var.get()

        try:
            # B: user input
            state = user_input_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node B error"))
            self.log(f"[IMG{img_num}] Node B done: user input parsed.")

            # C: scaling
            state = scaling_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node C error"))
            if "scale_mm_per_px" in state:
                self.log(f"[IMG{img_num}] Node C done: scale = {state.get('scale_mm_per_px', 0):.6f} mm/px.")
            else:
                sx = state.get("scale_sx_mm_per_px", 0)
                sy = state.get("scale_sy_mm_per_px", 0)
                self.log(f"[IMG{img_num}] Node C done: sx = {sx:.6f} mm/px, sy = {sy:.6f} mm/px.")

            # D: dependency
            state = dependency_node(state)
            if state.get("status") == "error":
                raise RuntimeError(state.get("error", "Node D error"))
            self.log(f"[IMG{img_num}] Node D done: payload ready.")

            # Update state
            if img_num == 1:
                self.state_img1 = state
                self.img1_processed = True
            else:
                self.state_img2 = state
                self.img2_processed = True

            self.log(f"[IMG{img_num}] Ready to combine with other image or execute independently.")

        except Exception as e:
            messagebox.showerror(f"Pipeline failed (Image {img_num})", str(e))
            self.log(f"[IMG{img_num}] Error in pipeline: {e}")

    def combine_and_execute(self):
        """Combine payloads from both images and execute CATIA."""
        if not self.img1_processed or not self.img2_processed:
            messagebox.showwarning(
                "Not ready",
                "Both images must be processed (A→D) first. Click 'Process Image 1/2' buttons."
            )
            return

        try:
            self.log("=" * 60)
            self.log("COMBINING BOTH IMAGES FOR SINGLE CATIA EXECUTION...")
            self.log("=" * 60)

            # Merge payloads: combine shapes from both
            combined_state = self.state_img1.copy()
            
            # Merge shapes_mm: add Image 2 shapes with new IDs
            shapes_img1 = combined_state.get("shapes_mm", [])
            shapes_img2 = self.state_img2.get("shapes_mm", [])
            
            if shapes_img2:
                # Adjust shape IDs from Image 2 to avoid conflicts
                max_id = max([s.get("shape_id", 0) for s in shapes_img1], default=0)
                for shape in shapes_img2:
                    shape["shape_id"] = int(shape.get("shape_id", 0)) + max_id
                
                combined_state["shapes_mm"] = shapes_img1 + shapes_img2
                self.log(f"Merged {len(shapes_img1)} shapes from IMG1 + {len(shapes_img2)} shapes from IMG2")
            
            # Both images use the same wall/window params (from GUI)
            # E: Execute CATIA with combined payload
            self.log("Executing CATIA with combined geometry...")
            combined_state = catia_node(combined_state)
            
            if combined_state.get("status") == "error":
                raise RuntimeError(combined_state.get("error", "Node E error"))

            self.log(f"✓ CATIA Execution Complete! Status = {combined_state.get('status')}")

            # Log CATIA output
            log_lines = combined_state.get("catia_log", [])
            if log_lines:
                self.log("----- CATIA LOG START -----")
                for line in log_lines:
                    self.log(line)
                self.log("----- CATIA LOG END -----")

            messagebox.showinfo("Success!", f"Both geometries combined in single CATIA file.\nStatus: {combined_state.get('status')}")

        except Exception as e:
            messagebox.showerror("Combine & Execute failed", str(e))
            self.log(f"Error during combination: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = DualCornerToCatiaApp(root)
    root.mainloop()
