import clip
import torch
from PIL import Image
import cv2

device = "cuda" 
model, preprocess = clip.load("ViT-B/32", device=device)

# Функция получения эмбеддинга изображения
def get_image_embedding(image_paths):
    img_bgr = cv2.imread(image_paths)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    img_input = preprocess(pil_img).unsqueeze(0).to(device)

    with torch.no_grad():
        img_features = model.encode_image(img_input)
    return img_features/img_features.norm(dim=-1, keepdim=True)

# Функция получения эмбеддинга текста
def get_text_embedding(text_list):
    text_tokens = clip.tokenize(text_list).to(device)
    with torch.no_grad():
        text_features = model.encode_text(text_tokens)
    return text_features / text_features.norm(dim=-1, keepdim=True)

def get_style_season(image_embedding, categories):
    if categories == 'style':
        list_categories = ['casual', 'smart casual', 'business', 'formal', 'sporty', 'streetwear', 'athleisure', 'vintage', 'retro', 'romantic', 
                           'grunge', 'punk', 'preppy', 'minimalist', 'classic', 'glamorous']
    elif categories == 'season':
        list_categories = ['winter', 'summer', 'spring', 'fall']
    style_embeddings = get_text_embedding(list_categories)

    similarities = (image_embedding @ style_embeddings.T).squeeze(0) 
    best_idx = similarities.argmax().item()
    best_style = list_categories[best_idx]
    return best_style
