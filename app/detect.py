import torch
from transformers import Owlv2Processor, Owlv2ForObjectDetection
from app.clip_model import DEVICE

NAME = "google/owlv2-base-patch16-ensemble"
PROC = Owlv2Processor.from_pretrained(NAME)
DET = Owlv2ForObjectDetection.from_pretrained(NAME).to(DEVICE).eval()
LABELS = ["a shoe", "a bag", "a dress", "a shirt", "a pair of trousers",
          "a watch", "sunglasses", "a cap", "a chair", "a lamp"]

@torch.no_grad()
def detect(img, threshold=0.2):
    out = DET(**PROC(text=[LABELS], images=img, return_tensors="pt").to(DEVICE))
    side = max(img.size)  # OWLv2 pads the image to a square
    res = PROC.post_process_grounded_object_detection(
        out, threshold=threshold, target_sizes=torch.tensor([[side, side]], device=DEVICE))[0]
    boxes = []
    for score, label, box in zip(res["scores"], res["labels"], res["boxes"]):
        x0, y0, x1, y1 = (max(0, round(v)) for v in box.tolist())
        boxes.append({"label": LABELS[int(label)], "score": round(float(score), 3),
                      "box": [x0, y0, min(x1, img.width), min(y1, img.height)]})
    return sorted(boxes, key=lambda b: -b["score"])[:5]