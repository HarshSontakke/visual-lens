from fastapi import HTTPException
from transformers import pipeline
from app.clip_model import DEVICE, encode_image, encode_text

NSFW = pipeline("image-classification", model="Falconsai/nsfw_image_detection", device=DEVICE)
SAFE = ["a product photo"]
HARMFUL = ["graphic violence", "blood or gore", "a weapon", "self-harm", "a hateful symbol"]
NOT_PRODUCT = ["a selfie of a person", "a screenshot of text", "a landscape"]
PROMPTS = SAFE + HARMFUL + NOT_PRODUCT
PROMPT_VECS = encode_text(PROMPTS)
BLOCKED = "This image can't be processed. Please upload a photo of a product."

def check(img):
    """Blocks unsafe images. Returns (image vector, warning or None)."""
    nsfw = next((r["score"] for r in NSFW(img) if r["label"] == "nsfw"), 0.0)
    if nsfw >= 0.8:
        raise HTTPException(422, BLOCKED)
    vec = encode_image(img)
    probs = (100 * vec @ PROMPT_VECS.T).softmax(-1)
    top = PROMPTS[int(probs.argmax())]
    if top in HARMFUL and float(probs.max()) > 0.5:
        raise HTTPException(422, BLOCKED)
    warning = "We couldn't find a product. Try a closer, well-lit photo." if top in NOT_PRODUCT else None
    return vec, warning