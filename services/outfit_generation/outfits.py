import pymysql
import numpy as np
from typing import List, Dict
from pymysql.cursors import DictCursor 
import os
from services.outfit_generation.outfits_img import compose_outfit_image
from services.pipeline.work_sql import add_outfit
import random 

THRESHOLD_ALL = 0.35
THRESHOLD_PAIR = 0.35

# Категории как строки (а не ID)
TOP_RUBASKI = ['shirt, blouse', 'top, t-shirt, sweatshirt']
UP = ['sweater', 'cardigan', 'jacket', 'vest']
KURTKI = ['jacket', 'coat', 'cape']
DOWN = ['pants', 'shorts', 'skirt']
IN_UP_DOWN = ['dress', 'jumpsuit']
ACCESSORIES = ['glasses', 'hat', 'headband, head covering, hair accessory', 'tie', 'glove', 'watch', 'scarf', 'bag, wallet']
KOLGOTKI = ['tights, stockings', 'leg warmer']
SHOE = ['shoe', 'sock']
SUMKI = ['bag, wallet'] 
IGNORED_CLASSES = [
    'umbrella', 'hood', 'collar', 'lapel', 'epaulette', 'sleeve', 'pocket', 'neckline', 'buckle',
    'zipper', 'applique', 'bead', 'bow', 'flower', 'fringe', 'ribbon', 'rivet', 'ruffle', 'sequin', 'tassel'
]

# Обязательные и не обязательные категории для образов 
SEASON_RULES = {
    "summer": {
        "required": [[TOP_RUBASKI, DOWN, SHOE], [IN_UP_DOWN, SHOE]],
        "optional": [KOLGOTKI, SUMKI, ACCESSORIES, UP],
    },
    "fall": {
        "required": [[TOP_RUBASKI, DOWN, SHOE, KURTKI], [IN_UP_DOWN, SHOE, KURTKI]],
        "optional": [KOLGOTKI, SUMKI, ACCESSORIES, UP],
    },
    "winter": {
        "required": [[TOP_RUBASKI, DOWN, SHOE, KURTKI], [IN_UP_DOWN, SHOE, KURTKI]],
        "optional": [KOLGOTKI, SUMKI, ACCESSORIES, UP],
    },
    "spring": {
        "required": [[TOP_RUBASKI, DOWN, SHOE, UP, KURTKI], [IN_UP_DOWN, SHOE, UP, KURTKI]],
        "optional": [KOLGOTKI, SUMKI, ACCESSORIES],
    },
}

def get_user_id(conn, telegram_id: int) -> int:
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE telegram_id = %s", (telegram_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError(f"Пользователь с telegram_id={telegram_id} не найден")
        return row['id']

def load_user_items(conn, user_id: int, season: str) -> List[Dict]:
    with conn.cursor() as cursor:
        query = """
        SELECT image_path, category, embedding 
        FROM items 
        WHERE user_id = %s AND season = %s
        """
        cursor.execute(query, (user_id, season))
        rows = cursor.fetchall()

    items = []
    for row in rows:
        if row['category'] in IGNORED_CLASSES:
            continue
        if row['embedding'] is not None:
            emb = np.frombuffer(row['embedding'], dtype=np.float16)
        items.append({
            "image_path": row['image_path'],
            "category": row['category'],
            "embedding": emb
        })
    return items

def is_compatible(items: List[Dict]) -> bool:
    embeddings = [item["embedding"] for item in items]
    embeddings = np.stack(embeddings) 
    norm = np.linalg.norm(embeddings, axis=1, keepdims=True) + 1e-8 
    normed = embeddings / norm 
    similarity_matrix = np.dot(normed, normed.T) 
    triu_indices = np.triu_indices(len(items), k=1) 
    sim_scores = similarity_matrix[triu_indices] 

    if np.mean(sim_scores) < THRESHOLD_ALL: 
        return False
    if np.any(sim_scores < THRESHOLD_PAIR): 
        return False
    return True

def select_compatible_optionals(required_items: List[Dict], all_items: List[Dict], optional_groups: List[List[str]]) -> List[Dict]:
    optionals = []
    for group in optional_groups:
        group_candidates = [item for item in all_items if item["category"] in group]
        random.shuffle(group_candidates)
        for item in group_candidates:
            test_outfit = required_items + optionals + [item]
            if is_compatible(test_outfit):
                optionals.append(item)
                break
    return optionals

def generate_outfits(conn, telegram_id: int, season: str) -> List[List[str]]:
    user_id = get_user_id(conn, telegram_id)
    items = load_user_items(conn, user_id, season)

    rules = SEASON_RULES[season]
    valid_outfits = []
    used_outfits = set()
    for variant in rules["required"]: 
        candidate_groups = []
        flag = True
        for group in variant:
            candidates = [item for item in items if item["category"] in group]
            if not candidates:
                flag = False
                break  
            random.shuffle(candidates)
            candidate_groups.append(candidates)
        if flag:
            for _ in range(20):  
                
                combo = [random.choice(group) for group in candidate_groups]

                if not is_compatible(combo):
                    continue

                optional_items = select_compatible_optionals(combo, items, rules["optional"])
                full_outfit = combo + optional_items

                outfit_ids = tuple(sorted(item["image_path"] for item in full_outfit))
                if outfit_ids in used_outfits:
                    continue
                used_outfits.add(outfit_ids)

                valid_outfits.append([item["image_path"] for item in full_outfit])
    return valid_outfits

def outfit_create(season, telegram_id):
    conn = pymysql.connect(
        host='localhost',
        user='root',
        password='08022002ValiaV/', 
        database='fashion_bot', 
        charset='utf8mb4',
        cursorclass=DictCursor,
        binary_prefix=True
    ) 

    id_folder = f'C:/Users/konki/Desktop/all/bot_telega/fashion-bot/storage/outfits/{telegram_id}'
    os.makedirs(id_folder, exist_ok=True)
    outfits = generate_outfits(conn, telegram_id, season)
    count = 0
    res = []
    for _, outfit in enumerate(outfits):
        count += 1
        res_outfit = os.path.join(id_folder, f'outfits_{count}.png')
        res.append(res_outfit)
        compose_outfit_image(outfit, res_outfit)
        add_outfit(telegram_id, res_outfit, season)
        if count > 5:
            break
    print(f'Создано {count} образов')
    conn.close()
    print('end')

    return res
