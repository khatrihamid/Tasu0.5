from PIL import Image
import numpy as np

def process_image(path, threshold=128):
    img = Image.open(path).convert("L")
    arr = np.array(img)
    bw = (arr < threshold).astype(int)
    return bw
