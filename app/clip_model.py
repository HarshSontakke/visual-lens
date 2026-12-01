import torch, open_clip
from PIL import Image

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODEL, _, PREPROCESS = open_clip.create_model_and_transforms(
    "ViT-B-32", pretrained="openai", device=DEVICE)
MODEL.eval()
TOKENIZER = open_clip.get_tokenizer("ViT-B-32")

@torch.no_grad()
def encode_image(img: Image.Image) -> torch.Tensor:
    v = MODEL.encode_image(PREPROCESS(img).unsqueeze(0).to(DEVICE))
    return (v / v.norm(dim=-1, keepdim=True))[0].float().cpu()

@torch.no_grad()
def encode_text(texts: list[str]) -> torch.Tensor:
    v = MODEL.encode_text(TOKENIZER(texts).to(DEVICE))
    return (v / v.norm(dim=-1, keepdim=True)).float().cpu()