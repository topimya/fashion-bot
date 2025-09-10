import os
import numpy as np
from services.pipeline.yolo_segme import yolo_seg
from services.pipeline.sam_segme import sam_seg
from services.pipeline.image_utils import img_utils
from services.pipeline.clip_my import get_image_embedding, get_style_season
from services.pipeline.work_sql import add_items, add_users 

NAMES = ['shirt, blouse', 'top, t-shirt, sweatshirt', 'sweater', 'cardigan', 'jacket', 'vest', 'pants', 'shorts', 'skirt', 'coat', 'dress', 'jumpsuit', 
        'cape', 'glasses', 'hat', 'headband, head covering, hair accessory', 'tie', 'glove', 'watch', 'belt', 'leg warmer', 'tights, stockings', 'sock',
        'shoe', 'bag, wallet', 'scarf', 'umbrella', 'hood', 'collar', 'lapel', 'epaulette', 'sleeve', 'pocket', 'neckline', 'buckle', 'zipper', 'applique', 
        'bead', 'bow', 'flower', 'fringe', 'ribbon', 'rivet', 'ruffle', 'sequin', 'tassel']

IMG_DIR = 'fashion-bot/storage/raw'
PNG_DIR = 'fashion-bot/storage/res'
all_cls = []

TOP_RUBASKI = [0, 1]
UP = [2, 3, 4, 5]
KURTKI = [4, 9, 12]
DOWN = [6, 7, 8]
IN_UP_DOWN = [10, 11]
ACCESSORIES = [13, 14, 15, 16, 17, 18, 19, 25, 26]
KOLGOTKI = [20, 21, 22]
SHOE = [23]
SUMKI = [24]
IGNORED_CLASSES = [27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45]

def to_blob(embedding_tensor):
    arr = embedding_tensor
    return arr.tobytes()

def save_img(user_raw, user_telegram_id, username):
    user_path = os.path.join(PNG_DIR, str(user_telegram_id))
    os.makedirs(user_path, exist_ok=True)
    add_users(user_telegram_id, username)
    count = 0
    for _, _, files in os.walk(user_raw):
        for img in files:
            count += 1
            print(f'Сделано {count}', end='\r')
            img_path = os.path.join(user_raw, img)

            yolo_box, cls = yolo_seg(img_path)
            if len(yolo_box) == 0:
                continue

            mask_sam = sam_seg(img_path, yolo_box)
            if mask_sam is None:
                continue

            imgs_names = img_utils(mask_sam, img_path, cls, user_path)
            for name in imgs_names:
                filename = name 
                cls = int(name.split('_')[1])
                category_name = NAMES[cls]

                img_full_path = os.path.join(user_path, filename)
                embedding_vector = get_image_embedding(img_full_path)  
                embedding_str = to_blob(embedding_vector.detach().cpu().numpy()) 
                style = get_style_season(embedding_vector, 'style')
                season = get_style_season(embedding_vector, 'season')
                add_items(user_telegram_id, img_full_path, category_name, style, season, embedding_str)
            os.remove(img_path)

def process(user_telegram_id, username):
    user_raw = os.path.join(IMG_DIR, str(user_telegram_id))
    save_img(user_raw, user_telegram_id, username)
