import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from bson import ObjectId

from database import db, create_document, get_documents
from schemas import Product

app = FastAPI(title="ELEVARÉ API", description="Backend for ELEVARÉ store")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProductOut(Product):
    id: Optional[str] = None


@app.get("/")
def read_root():
    return {"message": "ELEVARÉ API running"}


@app.get("/api/hello")
def hello():
    return {"message": "Hello from ELEVARÉ backend"}


@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": None,
        "database_name": None,
        "connection_status": "Not Connected",
        "collections": []
    }

    try:
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
            response["database_name"] = db.name if hasattr(db, 'name') else "✅ Connected"
            response["connection_status"] = "Connected"
            try:
                collections = db.list_collection_names()
                response["collections"] = collections[:10]
                response["database"] = "✅ Connected & Working"
            except Exception as e:
                response["database"] = f"⚠️  Connected but Error: {str(e)[:50]}"
        else:
            response["database"] = "⚠️  Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:50]}"

    return response


# Utilities

def _serialize_product(doc: dict) -> dict:
    if not doc:
        return {}
    doc["id"] = str(doc.get("_id")) if doc.get("_id") else None
    doc.pop("_id", None)
    return doc


# Seed sample products if collection empty
@app.post("/api/seed", response_model=dict)
def seed_products():
    if db is None:
        raise HTTPException(status_code=500, detail="Database not configured")
    count = db["product"].count_documents({})
    if count > 0:
        return {"status": "ok", "message": "Products already exist"}

    samples = [
        Product(
            title="Ascend Heavyweight Tee",
            description="Premium 300gsm cotton tee with structured drape.",
            price=58.0,
            category="tops",
            images=[
                "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?q=80&w=1200&auto=format&fit=crop",
            ],
            colors=["onyx", "bone", "charcoal"],
            sizes=["S", "M", "L", "XL"],
            featured=True
        ),
        Product(
            title="Vector Tech Cargo",
            description="Tapered cargo with articulated knees and matte hardware.",
            price=118.0,
            category="bottoms",
            images=[
                "https://images.unsplash.com/photo-1516826957135-700dedea698c?q=80&w=1200&auto=format&fit=crop",
            ],
            colors=["graphite", "sage"],
            sizes=["28", "30", "32", "34"],
            featured=False
        ),
        Product(
            title="Apex Modular Jacket",
            description="Weatherproof shell with removable insulated liner.",
            price=228.0,
            category="outerwear",
            images=[
                "https://images.unsplash.com/photo-1520975922284-97e4c43a6b6b?q=80&w=1200&auto=format&fit=crop",
            ],
            colors=["storm", "obsidian"],
            sizes=["S", "M", "L", "XL"],
            featured=True
        ),
    ]

    for p in samples:
        create_document("product", p)

    return {"status": "ok", "inserted": len(samples)}


@app.get("/api/products", response_model=List[ProductOut])
def list_products(limit: Optional[int] = None, featured: Optional[bool] = None):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not configured")
    filter_dict = {}
    if featured is not None:
        filter_dict["featured"] = featured
    docs = get_documents("product", filter_dict=filter_dict, limit=limit)
    return [_serialize_product(d) for d in docs]


@app.post("/api/products", response_model=dict)
def create_product(product: Product):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not configured")
    inserted_id = create_document("product", product)
    return {"id": inserted_id}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
