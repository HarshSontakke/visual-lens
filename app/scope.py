"""Checks whether a photo shows a kind of product the catalog actually has.

The catalog is fashion and personal care (clothes, shoes, bags, watches, jewellery, makeup, perfume).
Without this check, a photo of earbuds still returns the "closest" catalog items, such as perfume bottles.
"""
from app.clip_model import encode_text

IN_CATALOG = [
    "clothing", "a t-shirt or shirt", "trousers or jeans", "a dress", "a saree or kurta", "a jacket or sweater",
    "shoes", "sandals or flip flops", "a handbag", "a backpack", "a wallet", "a belt", "a watch", "sunglasses",
    "jewellery", "a cap or hat", "socks", "a perfume bottle", "lipstick or makeup", "a deodorant", "nail polish",
    "a scarf or dupatta",
]
NOT_IN_CATALOG = [
    "earbuds", "headphones", "a smartphone", "a laptop", "a tablet", "a speaker", "a camera", "a computer mouse",
    "a keyboard", "a charger or cable", "a power bank", "a television", "a packet of chips", "a soft drink can",
    "a pen", "a desk", "a chair", "a sofa", "a lamp", "a car", "a bicycle", "a plant", "an animal", "a piano", "keys",
]
# After importing a kind of product (for example from Flipkart), add its name here so it is searched normally,
# e.g. NOW_IN_CATALOG = {"earbuds", "headphones", "a smartphone"}
NOW_IN_CATALOG: set[str] = set()

LABELS = IN_CATALOG + NOT_IN_CATALOG
TEXT = encode_text([f"a photo of {label}" for label in LABELS])
MIN_CONFIDENCE = 0.5  # raise it if normal products get blocked, lower it if out-of-catalog photos slip through


def scope(vec):
    """Returns (in_catalog, what_it_looks_like) for a normalised image vector."""
    probs = (100 * vec @ TEXT.T).softmax(-1)
    i = int(probs.argmax())
    label = LABELS[i]
    blocked = label in NOT_IN_CATALOG and label not in NOW_IN_CATALOG and float(probs[i]) >= MIN_CONFIDENCE
    return not blocked, label