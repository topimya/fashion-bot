import cv2
import os
import numpy as np
import re

CANVAS_SIZE = (1000, 1000, 4)

POSITION_GROUPS = {
    "TOP": (100, 50),
    "UP": (300, 50),
    "KURTKI": (500, 50),
    "DOWN": (100, 300),
    "IN_UP_DOWN": (300, 300),
    "SHOE": (100, 600),
    "SUMKI": (300, 600),
    "ACCESSORIES": (500, 600),
    "KOLGOTKI": (700, 600),
}

TOP_RUBASKI = [0, 1]
UP = [2, 3, 4, 5]
KURTKI = [4, 9, 12]
DOWN = [6, 7, 8]
IN_UP_DOWN = [10, 11]
ACCESSORIES = [13, 14, 15, 16, 17, 18, 24, 25]
KOLGOTKI = [20, 19]
SHOE = [22, 21]
SUMKI = [24]

def get_category(class_id):
    if class_id in TOP_RUBASKI:
        return "TOP"
    elif class_id in UP:
        return "UP"
    elif class_id in KURTKI:
        return "KURTKI"
    elif class_id in DOWN:
        return "DOWN"
    elif class_id in IN_UP_DOWN:
        return "IN_UP_DOWN"
    elif class_id in SHOE:
        return "SHOE"
    elif class_id in SUMKI:
        return "SUMKI"
    elif class_id in ACCESSORIES:
        return "ACCESSORIES"
    elif class_id in KOLGOTKI:
        return "KOLGOTKI"
    else:
        return None
    
def resize_with_aspect_ratio(image, max_size):
    h, w = image.shape[:2]
    scale = min(max_size[0] / w, max_size[1] / h)
    new_w = int(w * scale)
    new_h = int(h * scale)
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)

def parse_class_from_filename(filename):
    match = re.search(r'_(\d+)_', filename)
    return int(match.group(1)) if match else -1

def compose_outfit_image(file_list, output_path):
    canvas = np.ones(CANVAS_SIZE, dtype=np.uint8) * 255
    canvas[:, :, 3] = 255 

    placed_offsets = {key: 0 for key in POSITION_GROUPS}

    for item_path in file_list:
        filename = os.path.basename(item_path)
        if not filename.endswith('.png'):
            continue

        class_id = parse_class_from_filename(filename)
        category = get_category(class_id)

        if category is None: 
            continue

        item_img = cv2.imread(item_path, cv2.IMREAD_UNCHANGED)

        if item_img is None or item_img.shape[2] != 4:
            continue

        item_img = resize_with_aspect_ratio(item_img, (250, 250))

        base_x, base_y = POSITION_GROUPS[category]
        offset = placed_offsets[category]
        x = base_x + offset
        y = base_y

        h, w = item_img.shape[:2]
        if y + h > canvas.shape[0] or x + w > canvas.shape[1]:
            continue

        roi = canvas[y:y + h, x:x + w]
        b, g, r, a = cv2.split(item_img)
        alpha_mask = cv2.merge((a, a, a, a))

        roi = cv2.bitwise_and(roi, 255 - alpha_mask)
        item_img = cv2.bitwise_and(item_img, alpha_mask)
        canvas[y:y + h, x:x + w] = cv2.add(roi, item_img)

        placed_offsets[category] += 200  
        

    cv2.imwrite(output_path, canvas)