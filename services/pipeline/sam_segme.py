import numpy as np
from ultralytics import SAM

DEVICE = 'cuda'
MODEL = SAM('fashion-bot/weights/sam2_b.pt').to(DEVICE)
def sam_seg(img, box):
    sam_res = MODEL(img, bboxes=box, device=DEVICE, verbose=False)
    if not sam_res:
        return
    
    masks = sam_res[0].masks.data.cpu().numpy()
    masks = masks.astype(int)

    return masks