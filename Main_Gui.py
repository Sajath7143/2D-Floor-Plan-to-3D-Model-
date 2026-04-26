import os
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk

from PIL import Image, ImageTk

from nodes.corner_detection_nod  import PrecisionCornerDetector  
from nodes.secondnode  import secondnode
from nodes.thirdnode import thirdnode
from nodes.fourth import fouthnode
from nodes.fifth import fifthnode


class CornerToCatiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("2D → 3D (Corners → CATIA)")

        self.state = {}
        self.image_tk = None  # keep reference

        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.grid(row=0, column=0, sticky="nsew")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # --- file selection ---
        file_frame = ttk.LabelFrame(frm, text="1. Image Input")
        file_frame.grid(row=0, column=0, sticky="ew", pady=5)

        self.img_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.img_path_var, width=50).grid(
            row=0, column=0, padx=5, pady=5, sticky="ew"
        )
        ttk.Button(file_frame, text="Browse...", command=self.browse_image).grid(
            row=0, column=1, padx=5, pady=5
        )

        ttk.Button(file_frame, text="Detect Corners", command=self.run_corner_detection).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5
        )

        # --- image preview ---
        preview_frame = ttk.LabelFrame(frm, text="Detected Corners Preview")
        preview_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(1, weight=1)

        self.preview_label = ttk.Label(preview_frame)
        self.preview_label.pack(fill="both", expand=True)

        # --- scale + pad inputs ---
        params_frame = ttk.LabelFrame(frm, text="2. Scale & CATIA Params")
        params_frame.grid(row=2, column=0, sticky="ew", pady=5)

        # shape/corner reference
        self.shape_id_var = tk.StringVar(value="1")
        self.corner1_var = tk.StringVar(value="1")
        self.corner2_var = tk.StringVar(value="2")
        self.real_len_var = tk.StringVar(value="100.0")
        self.pad_len_var = tk.StringVar(value="10.0")
        self.template_path_var = tk.StringVar(value="")

        row = 0
        ttk.Label(params_frame, text="Ref Shape ID:").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.shape_id_var, width=6).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 1 #:").grid(row=row, column=2, sticky="e", padx=5)
        ttk.Entry(params_frame, textvariable=self.corner1_var, width=6).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Label(params_frame, text="Corner 2 #:").grid(row=row, column=4, sticky="e", padx=5)
        ttk.Entry(params_frame, textvariable=self.corner2_var, width=6).grid(row=row, column=5, sticky="w", padx=5)

        row += 1
        ttk.Label(params_frame, text="Real Length (mm):").grid(row=row, column=0, sticky="e", padx=5, pady=2)
        ttk.Entry(params_frame, textvariable=self.real_len_var, width=10).grid(row=row, column=1, sticky="w", padx=5)

        ttk.Label(params_frame, text="Pad Length (mm):").grid(row=row, column=2, sticky="e", padx=5)
        ttk.Entry(params_frame, textvariable=self.pad_len_var, width=10).grid(row=row, column=3, sticky="w", padx=5)

        ttk.Button(params_frame, text="Generate 3D in CATIA", command=self.run_full_pipeline).grid(
            row=row, column=4, columnspan=2, padx=5, pady=5
        )

        row += 1
        ttk.Label(params_frame, text="Template CATPart (optional):").grid(
            row=row, column=0, sticky="e", padx=5, pady=2
        )
        ttk.Entry(params_frame, textvariable=self.template_path_var, width=40).grid(
            row=row, column=1, columnspan=3, sticky="ew", padx=5
        )
        ttk.Button(params_frame, text="Browse CATPart", command=self.browse_template).grid(
            row=row, column=4, padx=5
        )
        ttk.Button(params_frame, text="Update CATIA", command=self.run_catia_update).grid(
            row=row, column=5, padx=5
        )

        # --- log output ---
        log_frame = ttk.LabelFrame(frm, text="Log")
        log_frame.grid(row=3, column=0, sticky="nsew", pady=5)
        frm.rowconfigure(3, weight=0)

        self.log_text = tk.Text(log_frame, height=8)
        self.log_text.pack(fill="both", expand=True)

    def log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        print(msg)

    def browse_image(self):
        filetypes = [("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select 2D drawing", filetypes=filetypes)
        if path:
            self.img_path_var.set(path)
            self.state["image_path"] = path
            self.log(f"Selected image: {path}")

    def browse_template(self):
        filetypes = [("CATIA Part", "*.CATPart"), ("All files", "*.*")]
        path = filedialog.askopenfilename(title="Select CATIA template part", filetypes=filetypes)
        if path:
            self.template_path_var.set(path)
            self.state["catia_template_path"] = path
            self.log(f"Template part set: {path}")

    def run_corner_detection(self):
        if not self.img_path_var.get():
            messagebox.showwarning("No image", "Please select an image first.")
            return

        try:
            self.state["image_path"] = self.img_path_var.get()
            self.state = firstnode(self.state)
            if self.state.get("status") != "corners_detected":
                raise RuntimeError(self.state.get("error", "Unknown error in Node 1"))

            self.log(
                f"Node 1 done: {len(self.state.get('shapes_px', []))} shapes, "
                f"{self.state.get('total_corners', 0)} corners."
            )

            annotated = self.state.get("annotated_image_path")
            if annotated and os.path.isfile(annotated):
                self.show_preview_image(annotated)
            else:
                self.log("No annotated image found to preview.")

        except Exception as e:
            messagebox.showerror("Corner detection failed", str(e))
            self.log(f"Error in Node 1: {e}")

    def show_preview_image(self, path: str):
        img = Image.open(path)
        # resize for GUI if huge
        max_size = (600, 400)
        img.thumbnail(max_size, Image.LANCZOS)
        self.image_tk = ImageTk.PhotoImage(img)
        self.preview_label.configure(image=self.image_tk)

    def run_full_pipeline(self):
        try:
            # set reference from GUI
            self.state["scale_reference"] = {
                "shape_id": int(self.shape_id_var.get()),
                "corner1": int(self.corner1_var.get()),
                "corner2": int(self.corner2_var.get()),
                "real_length_mm": float(self.real_len_var.get()),
            }
            self.state["pad_length_mm"] = float(self.pad_len_var.get())
            if self.template_path_var.get():
                self.state["catia_template_path"] = self.template_path_var.get()

            # Node 2
            self.state = secondnode(self.state)
            self.log(f"Node 2 done: scale = {self.state['scale_mm_per_px']:.6f} mm/px")

            # Node 3
            self.state = thirdnode(self.state)
            self.log("Node 3 done: coordinates converted to mm.")

            # Node 4
            self.state = fouthnode(self.state)
            self.log("Node 4 done: CATIA Part & Sketch ready.")

            # Node 5
            self.state = fifthnode(self.state)
            res = self.state.get("catia_result", {})
            self.log(
                f"Node 5 done: model created for shape {res.get('shape_id')} "
                f"with pad {res.get('pad_length_mm')} mm"
            )
            messagebox.showinfo("Success", "3D model generated in CATIA!")

        except Exception as e:
            messagebox.showerror("Pipeline failed", str(e))
            self.log(f"Error in pipeline: {e}")

    def run_catia_update(self):
        """Re-run CATIA execution using current pad length/template without repeating detection."""
        try:
            self.state["pad_length_mm"] = float(self.pad_len_var.get())
            if self.template_path_var.get():
                self.state["catia_template_path"] = self.template_path_var.get()

            # Rebuild payload if missing or outdated
            if not self.state.get("catia_payload"):
                self.state = fouthnode(self.state)
                self.log("Node 4 rebuilt CATIA payload.")
            else:
                self.state["catia_payload"]["pad_length_mm"] = self.state["pad_length_mm"]
                if self.state.get("catia_template_path"):
                    self.state["catia_payload"]["template_part_path"] = self.state["catia_template_path"]

            self.state = fifthnode(self.state)
            res = self.state.get("catia_result", {})
            self.log(
                f"CATIA update: shape {res.get('shape_id')} pad {res.get('pad_length_mm', self.state.get('pad_length_mm'))} mm"
            )
            messagebox.showinfo("Updated", "CATIA model updated with new settings.")

        except Exception as e:
            messagebox.showerror("CATIA update failed", str(e))
            self.log(f"Error during CATIA update: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = CornerToCatiaApp(root)
    root.mainloop()
