import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import auth, upload, parse, products, predict, deals, whatsapp

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Grocery AI Order Planner", version="1.0.0")

_origins = ["http://localhost:3000"]
_extra = os.getenv("FRONTEND_ORIGIN", "").strip()
if _extra:
    _origins += [o.strip() for o in _extra.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"name": "Grocery AI Order Planner", "status": "ok"}


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(upload.router, tags=["upload"])
app.include_router(parse.router, tags=["parse"])
app.include_router(products.router, tags=["products"])
app.include_router(predict.router, tags=["predict"])
app.include_router(deals.router, tags=["deals"])
app.include_router(whatsapp.router, tags=["whatsapp"])
