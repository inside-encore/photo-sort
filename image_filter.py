import cv2
import os
import shutil

# ==============================
# USER VARIABLES
# ==============================

PHOTOS = r"E:\Photograaphy and videographhy\Japan 25\sd2"
OUTPUT = r"E:\Photograaphy and videographhy\Japan 25\filtered"

START_AT = 1

# ==============================
# SETTINGS
# ==============================

SUPPORTED_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".bmp",
    ".tiff", ".tif", ".webp"
)

def fit_to_window(img, max_width=1280, max_height=720):
    h, w = img.shape[:2]

    scale = min(max_width / w, max_height / h)

    if scale >= 1:
        return img

    new_w = int(w * scale)
    new_h = int(h * scale)

    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

# ==============================
# RECURSIVELY FIND IMAGES
# ==============================

files = []

for root, dirs, filenames in os.walk(PHOTOS):
    for f in filenames:
        if f.lower().endswith(SUPPORTED_EXTENSIONS):
            files.append(os.path.join(root, f))

files.sort()

if len(files) == 0:
    print("No valid images found.")
    exit()

print(f"{len(files)} images loaded")

# ==============================
# STATE
# ==============================

index = max(0, min(START_AT - 1, len(files) - 1))
shortlist = set()

# ==============================
# WINDOW
# ==============================

cv2.namedWindow("PhotoSorter", cv2.WINDOW_NORMAL)

# ==============================
# MAIN LOOP
# ==============================

while True:

    path = files[index]
    img = cv2.imread(path)

    if img is None:
        print("Skipping unreadable image:", path)
        index = min(index + 1, len(files)-1)
        continue

    display = fit_to_window(img)

    filename = os.path.basename(path)
    folder = os.path.dirname(path)

    status = "SHORTLISTED" if path in shortlist else "not shortlisted"

    text1 = f"{index+1} / {len(files)}"
    text2 = filename
    text3 = f"Status: {status}"
    text4 = folder

    cv2.putText(display, text1, (20,40),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

    cv2.putText(display, text2, (20,80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

    cv2.putText(display, text3, (20,120),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,200,255), 2)

    cv2.putText(display, text4, (20,160),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200,200,200), 1)

    cv2.imshow("PhotoSorter", display)
    cv2.resizeWindow("PhotoSorter", display.shape[1], display.shape[0])

    key = cv2.waitKey(0)

    # NEXT (D or Right Arrow)
    if key in [ord('d'), 83]:
        index = min(index + 1, len(files)-1)

    # PREVIOUS (A or Left Arrow)
    elif key in [ord('a'), 81]:
        index = max(index - 1, 0)

    # TOGGLE SHORTLIST (S)
    elif key == ord('s'):
        if path in shortlist:
            shortlist.remove(path)
            print("Removed:", filename)
        else:
            shortlist.add(path)
            print("Added:", filename)

    # FIRST IMAGE (Home)
    elif key == 36:
        index = 0

    # LAST IMAGE (End)
    elif key == 35:
        index = len(files) - 1

    # QUIT (Q)
    elif key == ord('q'):
        break

# ==============================
# COPY SHORTLIST
# ==============================

os.makedirs(OUTPUT, exist_ok=True)

print("\nCopying shortlisted images...")

for path in shortlist:
    name = os.path.basename(path)
    dest = os.path.join(OUTPUT, name)

    shutil.copy2(path, dest)

print(f"{len(shortlist)} images copied to:")
print(OUTPUT)

cv2.destroyAllWindows()