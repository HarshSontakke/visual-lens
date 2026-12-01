import json, numpy as np, pandas as pd
from qdrant_client import models
from app.db import client

catalog = pd.read_parquet("data/catalog.parquet")
vecs = np.load("data/embeddings.npy")
assert len(catalog) == len(vecs), "catalog and embeddings are out of sync"

if client.collection_exists("products"):
    client.delete_collection("products")
client.create_collection("products", vectors_config=models.VectorParams(
    size=512, distance=models.Distance.COSINE))
client.create_payload_index("products", "price", models.PayloadSchemaType.FLOAT)
for field in ["brand", "category", "article_type", "colour", "gender"]:
    client.create_payload_index("products", field, models.PayloadSchemaType.KEYWORD)

payloads = json.loads(catalog.to_json(orient="records"))  # NaN -> null
client.upload_collection("products", vectors=vecs, payload=payloads,
                         ids=catalog.id.tolist(), batch_size=256)
print(client.count("products").count, "products indexed")