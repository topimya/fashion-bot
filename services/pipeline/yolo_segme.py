from ultralytics import YOLO

DEVICE = 'cuda'
MODEL = YOLO('fashion-bot/weights/best.pt').to(DEVICE)
def yolo_seg(img):
    yolo_res = MODEL(img, verbose=False, device=DEVICE)

    res = yolo_res[0].boxes.xyxy.cpu().numpy()
    cls_res = yolo_res[0].boxes.cls.cpu().numpy()
    return res, cls_res 