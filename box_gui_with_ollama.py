import math
import json
import requests
import tkinter as tk
import win32com.client as win32

# --------------------------
# --------------------------

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "llama3.1"   # ollllllllllllllllama name

def ask_ollama(prompt: str) -> str:
    """Send a prompt to a local Ollama model and return the text reply."""
    payload = {
        "model": "llama3.1",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "stream": False
    }
    resp = requests.post(OLLAMA_URL, json=payload)
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]


def parse_box_description(text: str):
    """
    Ask the LLM to convert the user text into:
    length_mm, width_mm, height_mm, n_boxes
    """
    system_prompt = """
You are a strict JSON parser for box geometry.

The user will describe rectangular boxes in natural language, for example:
- "Make 5 boxes, 40x30x20"
- "Create 7 boxes of size 50 by 40 by 25 millimeters"
- "I want 3 boxes, each 100 mm long, 60 mm wide and 40 mm high"

Your task:
1. Understand the description.
2. Extract four numeric values:
   - length_mm (float)
   - width_mm (float)
   - height_mm (float)
   - n_boxes (int)
3. If any dimension is missing, assume length = width = height = 20.
4. If number of boxes is missing, assume n_boxes = 1.
5. Respond with ONLY valid JSON, no explanation, no extra text.

Example output:
{"length_mm": 40, "width_mm": 30, "height_mm": 20, "n_boxes": 5}
"""
    full_prompt = system_prompt + "\n\nUser: " + text
    reply = ask_ollama(full_prompt)

    # Json ne vilikkanam
    params = json.loads(reply)
    return params


# --------------------------
# CATIA geometry mathram
# --------------------------

def generate_boxes_in_catia(length, width, height, n_boxes):
    """Create n_boxes boxes of size LxWxH in CATIA, arranged in a grid."""
    # connect to CATIA
    catia = win32.Dispatch("CATIA.Application")
    catia.Visible = True

    documents = catia.Documents
    part_doc = documents.Add("Part")
    part = part_doc.Part
    bodies = part.Bodies
    body = bodies.Item("PartBody")
    shape_factory = part.ShapeFactory

    sketches = body.Sketches
    origin = part.OriginElements
    plane_xy = origin.PlaneXY

    gap = 10.0
    cols = math.ceil(math.sqrt(n_boxes))

    for i in range(n_boxes):
        row = i // cols
        col = i % cols

        x0 = col * (length + gap)
        y0 = row * (width + gap)

        sketch = sketches.Add(plane_xy)
        part.InWorkObject = sketch

        sketch.OpenEdition()
        factory2D = sketch.OpenEdition()

        # rectangle undakkanam
        factory2D.CreateLine(x0,             y0,
                             x0 + length,    y0)
        factory2D.CreateLine(x0 + length,    y0,
                             x0 + length,    y0 + width)
        factory2D.CreateLine(x0 + length,    y0 + width,
                             x0,             y0 + width)
        factory2D.CreateLine(x0,             y0 + width,
                             x0,             y0)

        sketch.CloseEdition()
        part.InWorkObject = body

        pad = shape_factory.AddNewPad(sketch, height)
        pad.Name = f"Box_{i+1}"

    part.Update()


# --------------------------
# GUI callbacks
# --------------------------

def on_generate_clicked():
    try:
        description = entry_text.get()
        if not description.strip():
            status_label.config(text="Please type a description first.")
            return

        status_label.config(text="Asking LLM...")
        root.update_idletasks()

        params = parse_box_description(description)

        length = float(params["length_mm"])
        width = float(params["width_mm"])
        height = float(params["height_mm"])
        n_boxes = int(params["n_boxes"])

        status_label.config(
            text=f"LLM parsed → L={length}, W={width}, H={height}, n={n_boxes}. Creating in CATIA..."
        )
        root.update_idletasks()

        generate_boxes_in_catia(length, width, height, n_boxes)

        status_label.config(text=f"Done ✅ Created {n_boxes} boxes in CATIA.")

    except Exception as e:
        status_label.config(text=f"Error: {e}")


# --------------------------
# GUI definition
# --------------------------

root = tk.Tk()
root.title("AI Box Generator (Ollama + CATIA)")

tk.Label(root, text="Describe the boxes:").grid(row=0, column=0, padx=5, pady=5, sticky="w")

entry_text = tk.Entry(root, width=60)
entry_text.insert(0, "Make 7 boxes, each 40x30x20 mm")
entry_text.grid(row=1, column=0, padx=5, pady=5)

tk.Button(root,
          text="Generate",
          command=on_generate_clicked).grid(row=2, column=0, padx=5, pady=10)

status_label = tk.Label(root, text="", fg="blue")
status_label.grid(row=3, column=0, padx=5, pady=5)

root.mainloop()
