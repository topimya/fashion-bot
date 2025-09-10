import cv2
import numpy as np
import os

DECOR_CLASSES = [13, 14, 15, 16, 17, 18, 19, 24, 25, 26]
SHOE_CLASSES = [20, 21, 22, 23]
IGNORED_CLASSES = [27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45]

def img_utils(masks, img_path, classes, save_dir):
    img = cv2.imread(str(img_path))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    h, w = masks[0].shape
    threshold = 0.01 *(w*h)

    count = 0
    imgs_names = []
    pre_cls = []

    for i in range(0, len(classes)):
        cls = classes[i]
        if cls in IGNORED_CLASSES:
            continue
        if cls not in pre_cls:
            masked_path = masks[i].astype(np.uint8)
            name = f'{os.path.splitext(os.path.basename(img_path))[0]}_{int(cls)}_{count}.png'
            masked = img.copy()
            if cls in classes[i+1::]:
                for j in range(i+1, len(classes)):
                    if classes[j] != cls:
                        continue
                    else:
                        pre_cls.append(cls)
                        mask = masks[j].astype(np.uint8)
                        masked_path = np.maximum(masked_path, mask)
                        if cls not in classes[j+1::]:
                            break
            if (np.sum(masked_path) > threshold) or (cls in DECOR_CLASSES or cls in SHOE_CLASSES):
                alpha_channel = masked_path * 255
                masked[:, :, 3] = alpha_channel
                y, x = np.where(alpha_channel > 0)
                if len(x) > 0 and len(y) > 0:
                    x1, x2 = np.min(x), np.max(x)
                    y1, y2 = np.min(y), np.max(y)

                cropped = masked[y1:y2+1, x1:x2+1]
                
                save_path = os.path.join(save_dir, name)
                imgs_names.append(name)
                cv2.imwrite(save_path, cropped)
                count += 1

    return imgs_names