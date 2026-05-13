from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
from routes.chat_routes import router as chat_router
from routes.auth_routes import router as auth_router
from routes.rag_routes import router as rag_router
from mongo_client import MongoDBClient
from services.rag_bootstrap import bootstrap_json_knowledge
from dotenv import load_dotenv

# ==========================
# Load Environment Variables
# ==========================
load_dotenv()

# ==========================
# FastAPI App
# ==========================
app = FastAPI(title="AI Chatbot with MongoDB")
logger = logging.getLogger(__name__)

# ==========================
# MongoDB Instance
# ==========================
mongo = MongoDBClient()

# ==========================
# Startup Event
# ==========================
@app.on_event("startup")
def startup_db():
    mongo.connect_with_retry()
    app.state.mongo = mongo
    try:
        bootstrap_json_knowledge()
    except Exception as exc:
        logger.error(f"[RAG] Bootstrap ingest failed: {exc}")

# ==========================
# Shutdown Event
# ==========================
@app.on_event("shutdown")
def shutdown_db():
    mongo.close()

# ==========================
# CORS Middleware
# Allow all origins
# ==========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================
# Routes
# ==========================
app.include_router(auth_router, prefix="/auth")
app.include_router(chat_router)
app.include_router(rag_router)

# ==========================
# Health Check / Root Route
# ==========================
@app.get("/")
def home():
    return {"message": "AI Chatbot Running 🚀"}
