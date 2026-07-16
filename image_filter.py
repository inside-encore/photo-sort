import cv2
import os
import shutil
import json
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox

# ==============================
# CONFIG
# ==============================

CACHE_DIR = "cache"
CACHE_FILE = os.path.join(CACHE_DIR, "state.json")

SUPPORTED_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".bmp",
    ".tiff", ".tif", ".webp"
)

MAX_CATEGORIES = 10


# ==============================
# CACHE HANDLING
# ==============================

def load_cache():
    os.makedirs(CACHE_DIR, exist_ok=True)

    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            data = json.load(f)

            # ensure keys exist
            data.setdefault("files", {})
            data.setdefault("categories", {})
            data.setdefault("input_dirs", [])

            return data

    return {
        "files": {},
        "categories": {},
        "input_dirs": []
    }


def save_cache(data):
    with open(CACHE_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ==============================
# FILE GATHERING
# ==============================

def gather_files(dirs):
    files = []
    for d in dirs:
        for root, _, names in os.walk(d):
            for f in names:
                if f.lower().endswith(SUPPORTED_EXTENSIONS):
                    files.append(os.path.join(root, f))
    return sorted(files)


# ==============================
# IMAGE DISPLAY
# ==============================

def fit_to_window(img, max_width=1280, max_height=800):
    h, w = img.shape[:2]
    scale = min(max_width / w, max_height / h)

    if scale >= 1:
        return img

    return cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


# ==============================
# VIEWER
# ==============================

def run_viewer(input_dirs, categories):

    if not input_dirs:
        messagebox.showerror("Error", "No input folders selected")
        return

    if not categories:
        messagebox.showerror("Error", "No categories defined")
        return

    data = load_cache()
    data["categories"] = categories  # sync categories

    files = gather_files(input_dirs)

    if not files:
        messagebox.showerror("Error", "No images found")
        return

    # Resume at first unviewed image
    index = 0
    for i, path in enumerate(files):
        if path not in data["files"] or not data["files"][path].get("viewed", False):
            index = i
            break

    cv2.namedWindow("PhotoSorter", cv2.WINDOW_NORMAL)

    while True:
        path = files[index]

        img = cv2.imread(path)
        if img is None:
            index = min(index + 1, len(files) - 1)
            continue

        # Initialize state
        if path not in data["files"]:
            data["files"][path] = {"viewed": True, "category": None}
        else:
            data["files"][path]["viewed"] = True

        display = fit_to_window(img)

        # Info
        filename = os.path.basename(path)
        folder = os.path.dirname(path)
        info = data["files"][path]
        cat = info["category"]

        cat_name = categories.get(cat, {}).get("name", "None")

        text_lines = [
            f"{index+1}/{len(files)}",
            filename,
            f"Category: {cat} ({cat_name})",
            folder,
            "Keys: A/D = prev/next | 1-9 = assign | 0 = clear | Q = quit"
        ]

        y = 40
        for line in text_lines:
            cv2.putText(display, line, (20, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                        (255, 255, 255), 2)
            y += 35

        cv2.imshow("PhotoSorter", display)
        cv2.resizeWindow("PhotoSorter", display.shape[1], display.shape[0])

        key = cv2.waitKey(0)

        # NEXT
        if key in [ord('d'), 83]:
            index = min(index + 1, len(files) - 1)

        # PREV
        elif key in [ord('a'), 81]:
            index = max(index - 1, 0)

        # ASSIGN CATEGORY 1–9
        elif ord('1') <= key <= ord('9'):
            cat_id = int(chr(key))
            if cat_id in categories:
                data["files"][path]["category"] = cat_id
                print(f"Assigned {filename} -> {categories[cat_id]['name']}")

        # CLEAR CATEGORY
        elif key == ord('0'):
            data["files"][path]["category"] = None
            print(f"Cleared {filename}")

        # FIRST
        elif key == 36:
            index = 0

        # LAST
        elif key == 35:
            index = len(files) - 1

        # QUIT
        elif key == ord('q'):
            break

        save_cache(data)

    cv2.destroyAllWindows()


# ==============================
# EXPORT
# ==============================

def export_images(categories):
    data = load_cache()

    count = 0

    for path, info in data["files"].items():
        cat = info.get("category")

        if cat is None or cat not in categories:
            continue

        dest_dir = categories[cat]["output"]
        os.makedirs(dest_dir, exist_ok=True)

        name = os.path.basename(path)
        dest = os.path.join(dest_dir, name)

        try:
            shutil.copy2(path, dest)
            count += 1
        except Exception as e:
            print("Error copying:", path, e)

    messagebox.showinfo("Export", f"{count} images exported.")


# ==============================
# GUI
# ==============================

class App:

    def __init__(self, root):
        self.root = root
        self.root.title("Photo Sorter")

        self.input_dirs = []
        self.categories = {}

        self.load_cache()

        self.build_ui()

    def build_ui(self):

        # ======================
        # INPUT FOLDERS
        # ======================
        tk.Label(self.root, text="Input Folders").pack()

        self.folder_listbox = tk.Listbox(self.root, width=80, height=6)
        self.folder_listbox.pack()

        tk.Button(self.root, text="Add Folder", command=self.add_folder).pack(pady=2)
        tk.Button(self.root, text="Edit Folder", command=self.edit_folder).pack(pady=2)
        tk.Button(self.root, text="Delete Folder", command=self.delete_folder).pack(pady=2)

        # ======================
        # CATEGORIES
        # ======================
        tk.Label(self.root, text="Categories").pack(pady=(10, 0))

        self.category_listbox = tk.Listbox(self.root, width=80, height=8)
        self.category_listbox.pack()

        tk.Button(self.root, text="Add Category", command=self.add_category).pack(pady=2)
        tk.Button(self.root, text="Edit Category", command=self.edit_category).pack(pady=2)
        tk.Button(self.root, text="Delete Category", command=self.delete_category).pack(pady=2)

        # ======================
        # ACTIONS
        # ======================
        tk.Button(self.root, text="Run Viewer", command=self.run).pack(pady=10)
        tk.Button(self.root, text="Export Images", command=self.export).pack(pady=5)

        self.refresh_lists()

    def refresh_lists(self):

        # FOLDERS
        self.folder_listbox.delete(0, tk.END)
        for path in self.input_dirs:
            self.folder_listbox.insert(tk.END, path)

        # CATEGORIES
        self.category_listbox.delete(0, tk.END)
        for k, v in self.categories.items():
            text = f"{k}: {v['name']} -> {v['output']}"
            self.category_listbox.insert(tk.END, text)

    def add_folder(self):
        path = filedialog.askdirectory()
        if path:
            self.input_dirs.append(path)
            self.save_cache()

        self.refresh_lists()

    def add_category(self):
        if len(self.categories) >= MAX_CATEGORIES:
            messagebox.showerror("Limit", "Max 10 categories")
            return

        name = simpledialog.askstring("Category", "Enter category name:")
        if not name:
            return

        output = filedialog.askdirectory(title="Select Output Folder")
        if not output:
            return

        index = len(self.categories) + 1
        self.categories[index] = {"name": name, "output": output}

        self.save_cache()
        self.refresh_lists()

    def run(self):
        run_viewer(self.input_dirs, self.categories)

    def export(self):
        export_images(self.categories)

    def load_cache(self):
        data = load_cache()

        self.categories = {int(k): v for k, v in data.get("categories", {}).items()}
        self.input_dirs = data.get("input_dirs", [])

    def save_cache(self):
        data = load_cache()

        data["categories"] = self.categories
        data["input_dirs"] = self.input_dirs

        save_cache(data)

    def edit_folder(self):
        selection = self.folder_listbox.curselection()
        if not selection:
            return

        index = selection[0]

        new_path = filedialog.askdirectory(title="Select New Folder")
        if new_path:
            self.input_dirs[index] = new_path
            self.save_cache()

        self.refresh_lists()


    def delete_folder(self):
        selection = self.folder_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        del self.input_dirs[index]

        self.save_cache()
        self.refresh_lists()

    def edit_category(self):
        selection = self.category_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        cat_id = list(self.categories.keys())[index]

        cat = self.categories[cat_id]

        # edit name
        new_name = simpledialog.askstring("Edit Name", "Category name:", initialvalue=cat["name"])
        if new_name:
            cat["name"] = new_name

        # edit output folder
        new_output = filedialog.askdirectory(title="Select Output Folder")
        if new_output:
            cat["output"] = new_output

        self.categories[cat_id] = cat

        self.save_cache()
        self.refresh_lists()


    def delete_category(self):
        selection = self.category_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        cat_id = list(self.categories.keys())[index]

        del self.categories[cat_id]

        # reindex categories to keep 1–N mapping clean
        new_categories = {}
        for i, (_, v) in enumerate(self.categories.items(), start=1):
            new_categories[i] = v

        self.categories = new_categories

        self.save_cache()
        self.refresh_lists()


# ==============================
# ENTRY POINT
# ==============================

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()