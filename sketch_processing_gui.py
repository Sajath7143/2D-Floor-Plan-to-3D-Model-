"""
LangGraph-Integrated GUI - Two-stage sketch processing workflow
Stage 1: Detect corners and show to user
Stage 2: Get user input and complete workflow (scaling, dependencies, DB, execution)
"""

import sys
import json
import cv2
import os
from pathlib import Path
from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage


class DetectionWorker(QThread):
    """Worker thread for Stage 1: Corner detection only."""
    progress = pyqtSignal(str)  # progress message
    done = pyqtSignal(dict, str, object)  # detection_data, image_path, cv_image
    error = pyqtSignal(str)  # error message
    
    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path
    
    def run(self):
        """Run corner detection using the corner detection node."""
        try:
            from nodes.firstnode import corner_detection_node
            
            self.progress.emit("Detecting corners in image...")
            
            # Use the corner detection node directly
            state = {'image_path': self.image_path}
            result_state = corner_detection_node(state)
            
            # Check if detection was successful
            if 'error' in result_state:
                self.error.emit(f"Detection failed: {result_state['error']}")
                return
            
            if 'shapes' not in result_state or not result_state['shapes']:
                self.error.emit("No corners detected in image")
                return
            
            # Prepare detection data in the expected format
            detection_data = {
                'image': os.path.basename(self.image_path),
                'total_shapes': len(result_state['shapes']),
                'total_corners': result_state.get('total_corners', 0),
                'shapes': result_state['shapes']
            }
            
            # Try to load the generated image from outputs folder
            image_path = Path(self.image_path)
            image_name = image_path.stem
            outputs_dir = Path(__file__).parent / 'outputs'
            output_image = outputs_dir / f"{image_name}_precision_corners.png"
            
            if output_image.exists():
                img = cv2.imread(str(output_image))
            else:
                # If no annotated image exists, use the original image
                img = cv2.imread(self.image_path)
            
            self.progress.emit(f"✓ Detected {detection_data['total_shapes']} shapes with {detection_data['total_corners']} corners")
            self.done.emit(detection_data, self.image_path, img)
                
        except Exception as e:
            self.error.emit(f"Detection error: {str(e)}")


class ProcessingWorker(QThread):
    """Worker thread for Stage 2: Complete workflow with user input."""
    progress = pyqtSignal(str, str)  # stage, message
    done = pyqtSignal(dict)  # final_state
    error = pyqtSignal(str)  # error message
    
    def __init__(self, image_path, user_input, detection_data):
        super().__init__()
        self.image_path = image_path
        self.user_input = user_input
        self.detection_data = detection_data
    
    def run(self):
        """Run nodes 2-6 of the workflow."""
        try:
            from graph.graph import build_sketch_processing_graph
            
            self.progress.emit("Node 2", "Parsing user input...")
            
            # Build the graph
            graph = build_sketch_processing_graph()
            
            # Prepare initial state with pre-loaded detection data
            initial_state = {
                "image_path": self.image_path,
                "user_input": self.user_input,
                "shapes": self.detection_data['shapes'],
                "total_corners": self.detection_data['total_corners'],
                "scale_values": {},
                "scaled_coordinates": [],
                "dependencies": [],
                "database_entries": [],
                "execution_order": [],
                "execution_results": [],
                "status": "corners_detected",  # Skip Node 1
                "error": ""
            }
            
            # Run the workflow (it will skip Node 1 since data is already loaded)
            final_state = graph.invoke(initial_state)
            
            # Check for errors
            if final_state.get('error'):
                self.error.emit(final_state['error'])
            else:
                self.done.emit(final_state)
                
        except Exception as e:
            self.error.emit(f"Processing error: {str(e)}\n{type(e).__name__}")


class GUI(QMainWindow):
    """Main GUI window for two-stage sketch processing workflow."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sketch Processing - Two-Stage Workflow")
        self.resize(1400, 800)
        
        self.img_path = None
        self.result_img = None
        self.detection_data = None  # Store detection results
        self.current_state = None
        
        # Default to sketches folder
        self.sketches_folder = os.path.join(os.path.dirname(__file__), "sketches")
        
        self.build_ui()
        self.set_dark()
    
    def build_ui(self):
        w = QWidget()
        v = QVBoxLayout(w)
        
        # Top row - File selection and stage controls
        h = QHBoxLayout()
        self.lbl = QLabel("No file selected")
        btn1 = QPushButton("Browse Image")
        btn1.clicked.connect(self.browse)
        
        self.detect_btn = QPushButton("Step 1: Detect Corners")
        self.detect_btn.setEnabled(False)
        self.detect_btn.clicked.connect(self.detect_corners)
        
        self.process_btn = QPushButton("Step 2: Process & Scale")
        self.process_btn.setEnabled(False)
        self.process_btn.clicked.connect(self.process_workflow)
        
        h.addWidget(self.lbl, 1)
        h.addWidget(btn1)
        h.addWidget(self.detect_btn)
        h.addWidget(self.process_btn)
        
        # Split view
        h2 = QHBoxLayout()
        
        # Left panel - Progress, results, and user input
        vl = QVBoxLayout()
        
        # Detection results
        vl.addWidget(QLabel("Detection Results:"))
        self.detection_txt = QTextEdit()
        self.detection_txt.setReadOnly(True)
        self.detection_txt.setMaximumHeight(150)
        vl.addWidget(self.detection_txt)
        
        # User input section (enabled after detection)
        vl.addWidget(QLabel("User Input (Scaling Instructions):"))
        self.user_input = QTextEdit()
        self.user_input.setPlaceholderText(
            "After detecting corners, enter scaling instructions:\n\n"
            "Examples:\n"
            "- Make it 100mm wide and 50mm tall\n"
            "- Scale the rectangle to 100x50\n"
            "- Width 100mm height 50mm"
        )
        self.user_input.setMaximumHeight(120)
        self.user_input.setEnabled(False)
        vl.addWidget(self.user_input)
        
        # Workflow progress
        vl.addWidget(QLabel("Workflow Progress:"))
        self.progress_txt = QTextEdit()
        self.progress_txt.setReadOnly(True)
        vl.addWidget(self.progress_txt)
        
        # Right panel - Image display
        vr = QVBoxLayout()
        vr.addWidget(QLabel("Detected Corners Visualization:"))
        self.img_view = QLabel("No image loaded")
        self.img_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_view.setStyleSheet("border: 2px solid #444;")
        vr.addWidget(self.img_view)
        
        h2.addLayout(vl, 2)
        h2.addLayout(vr, 3)
        
        v.addLayout(h)
        v.addLayout(h2)
        self.setCentralWidget(w)
    
    def set_dark(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #2b2b2b; color: #ddd; }
            QPushButton { background: #0078d4; color: white; padding: 10px; border: none; font-weight: bold; }
            QPushButton:hover { background: #1084d8; }
            QPushButton:disabled { background: #555; color: #888; }
            QTextEdit, QLabel { background: #1e1e1e; color: #ddd; border: 1px solid #444; padding: 5px; }
        """)
    
    def browse(self):
        # Start browsing from sketches folder if it exists
        start_dir = self.sketches_folder if os.path.exists(self.sketches_folder) else ""
        p, _ = QFileDialog.getOpenFileName(self, "Select Sketch Image", start_dir, "Images (*.png *.jpg *.jpeg *.bmp)")
        if p:
            self.img_path = p
            self.lbl.setText(Path(p).name)
            self.detect_btn.setEnabled(True)
            self.process_btn.setEnabled(False)
            self.detection_txt.clear()
            self.progress_txt.clear()
            self.user_input.clear()
            self.user_input.setEnabled(False)
            self.detection_data = None
    
    def detect_corners(self):
        """Stage 1: Detect corners and show to user."""
        if not self.img_path:
            return
        
        self.detect_btn.setEnabled(False)
        self.detection_txt.clear()
        self.progress_txt.clear()
        self.detection_txt.append("� Stage 1: Detecting corners...\n")
        
        # Start detection worker
        self.worker = DetectionWorker(self.img_path)
        self.worker.progress.connect(self.update_detection_progress)
        self.worker.done.connect(self.show_detection_results)
        self.worker.error.connect(self.show_detection_error)
        self.worker.start()
    
    def update_detection_progress(self, message):
        """Update detection progress."""
        self.detection_txt.append(message)
    
    def show_detection_results(self, detection_data, image_path, img):
        """Display detection results and enable user input."""
        self.detection_data = detection_data
        
        # Format detection results
        result_text = []
        result_text.append(f"✅ Detection Complete!\n")
        result_text.append(f"📊 Total Shapes: {detection_data['total_shapes']}")
        result_text.append(f"📍 Total Corners: {detection_data['total_corners']}\n")
        
        for shape in detection_data['shapes']:
            result_text.append(f"Shape {shape['shape_id']}: {shape['corner_count']} corners")
            for corner in shape['corners']:
                result_text.append(f"  C{corner['corner_number']}: ({corner['x']}, {corner['y']})")
        
        self.detection_txt.setText("\n".join(result_text))
        
        # Display image
        if img is not None:
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            h, w, c = rgb.shape
            q = QImage(rgb.data, w, h, c*w, QImage.Format.Format_RGB888)
            pm = QPixmap.fromImage(q).scaled(900, 700, Qt.AspectRatioMode.KeepAspectRatio)
            self.img_view.setPixmap(pm)
        
        # Enable user input and next step
        self.user_input.setEnabled(True)
        self.process_btn.setEnabled(True)
        self.detect_btn.setEnabled(True)
        
        self.progress_txt.append("✅ Stage 1 complete. Please enter scaling instructions and click 'Step 2: Process & Scale'")
    
    def show_detection_error(self, error_msg):
        """Show detection error."""
        self.detection_txt.append(f"\n❌ ERROR: {error_msg}")
        self.detect_btn.setEnabled(True)
        QMessageBox.critical(self, "Detection Error", error_msg)
    
    def process_workflow(self):
        """Stage 2: Process user input and complete workflow (nodes 2-6)."""
        if not self.detection_data:
            QMessageBox.warning(self, "No Detection Data", "Please detect corners first (Step 1)")
            return
        
        user_input = self.user_input.toPlainText().strip()
        if not user_input:
            QMessageBox.warning(
                self, 
                "Missing Input", 
                "Please provide scaling instructions before processing."
            )
            return
        
        self.process_btn.setEnabled(False)
        self.progress_txt.clear()
        self.progress_txt.append("🚀 Stage 2: Processing workflow...\n")
        
        # Start processing worker
        self.worker = ProcessingWorker(self.img_path, user_input, self.detection_data)
        self.worker.progress.connect(self.update_progress)
        self.worker.done.connect(self.display_final_results)
        self.worker.error.connect(self.show_processing_error)
        self.worker.start()
    
    def update_progress(self, stage, message):
        """Update workflow progress display."""
        self.progress_txt.append(f"📍 {stage}: {message}")
    
    def display_final_results(self, final_state):
        """Display the final workflow results."""
        self.current_state = final_state
        
        # Update progress
        self.progress_txt.append(f"\n✅ Workflow Complete!")
        self.progress_txt.append(f"   Status: {final_state['status']}\n")
        
        # Display detailed results
        result_text = self.format_results(final_state)
        self.progress_txt.append(result_text)
        
        self.process_btn.setEnabled(True)
        self.detect_btn.setEnabled(True)
    
    def format_results(self, state):
        """Format the final state into readable text."""
        lines = []
        lines.append("=" * 50)
        lines.append("FINAL RESULTS")
        lines.append("=" * 50)
        
        # Scaling
        lines.append(f"\n📏 SCALING:")
        if state['scale_values']:
            for key, val in state['scale_values'].items():
                lines.append(f"   {key}: {val}mm")
        else:
            lines.append("   No scaling applied")
        
        # Dependencies
        lines.append(f"\n🔗 DEPENDENCIES:")
        if state['dependencies']:
            for dep in state['dependencies']:
                # Handle both old and new dependency formats
                if 'shape' in dep and 'depends_on' in dep:
                    lines.append(f"   Shape {dep['shape']} depends on Shape {dep['depends_on']} ({dep.get('reason', 'N/A')})")
                elif 'shape_id' in dep:
                    # New format from dependency_processing_node
                    shape_id = dep['shape_id']
                    depends_on = dep.get('depends_on', [])
                    dep_type = dep.get('dependency_type', 'unknown')
                    if depends_on:
                        lines.append(f"   Shape {shape_id} depends on {depends_on} ({dep_type})")
                    else:
                        lines.append(f"   Shape {shape_id}: {dep_type}")
        else:
            lines.append("   No dependencies detected")
        
        # Execution order
        lines.append(f"\n⚡ EXECUTION ORDER:")
        for i, shape_ref in enumerate(state['execution_order'], 1):
            lines.append(f"   {i}. {shape_ref}")
        
        # Database
        lines.append(f"\n💾 DATABASE:")
        lines.append(f"   Entries created: {len(state['database_entries'])}")
        
        # Execution
        lines.append(f"\n🎯 CATIA EXECUTION:")
        for result in state['execution_results']:
            lines.append(f"   ✓ {result}")
        
        lines.append("\n" + "=" * 50)
        
        return "\n".join(lines)
    
    def show_processing_error(self, error_msg):
        """Display processing error message."""
        self.progress_txt.append(f"\n❌ ERROR: {error_msg}")
        self.process_btn.setEnabled(True)
        QMessageBox.critical(self, "Processing Error", error_msg)


if __name__ == "__main__":
    import os
    
    # Delete old database and create fresh version
    print("\n=== Initializing Sketch-CATIA Execution Database ===")
    
    db_path = os.path.join(os.path.dirname(__file__), 'sketch_catia_execution.db')
    if os.path.exists(db_path):
        os.remove(db_path)
        print("✅ Removed old database")
    
    from database.schema_setup import initialize_db
    initialize_db()
    print("=== Fresh Database Ready ===\n")
    
    app = QApplication(sys.argv)
    gui = GUI()
    gui.show()
    sys.exit(app.exec())
