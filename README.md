# Visual-Lens

Upload or snap a photo of a product and find visually similar products, with brand detection,
text-guided refinement ("but in blue") and price/brand filters.

## Project structure

```
Visual-Lens/
  app/                         FastAPI backend
    main.py                    routes: /api/search, /api/detect, /api/filters, /api/feedback, /api/health
    clip_model.py              CLIP loader + encode_image / encode_text
    db.py                      Qdrant client
    safety.py                  NSFW + harmful-content gate
    detect.py                  OWLv2 object detection (crop)
    query.py                   text -> filters + text-guided query vector
    brand.py                   OCR + neighbour-vote brand recognition
  scripts/
    index_qdrant.py            load embeddings + metadata into Qdrant
    search_cli.py              search from the terminal
    evaluate.py                Type precision@10, Recall@10
  notebooks/
    kaggle_prepare_catalog.py  cells for the Kaggle notebook (catalog + embeddings)
  data/                        git-ignored: catalog.parquet, embeddings.npy, images_384/, test/
  tests/                       pytest + safety test images
  frontend/                    React + Vite app (created in Phase 5 with npm create vite)
  docker-compose.yml           Qdrant
  requirements.txt
  experiments.md
```

## Setup

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
docker compose up -d
```

## Run

```powershell
uvicorn app.main:app --reload --port 8000
```
