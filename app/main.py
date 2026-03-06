from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
import os
import asyncio
import json
import tempfile
import shutil

from app.graph.workflow import claim_graph_app
from app.utils.logger import logger

# Import the new RAG processing service
from app.services.rag_service import RAGService

app = FastAPI(title="ClaimGuard - Insurance Claim Verification Bot")

# Models for the Chat API Request
class ChatRequest(BaseModel):
    question: str

@app.on_event("startup")
async def startup_event():
    logger.info("Starting up FastAPI application...")
    # Pre-build local ViT pipelines and RAG vector indexes so runtime responses are fast
    from app.services.vision_service import VisionService
    VisionService._init_model()
    RAGService.build_index()

@app.post("/submit-claim")
async def process_claim(
    customer_name: str = Form(...),
    vehicle_registration_no: str = Form(...),
    damage_description: str = Form(...),
    claim_type: str = Form("partial_damage"),
    repair_estimate: float = Form(0),
    vehicle_photo: UploadFile = File(...)
):
    logger.info(f"Received new claim submission for {customer_name}")
    
    # Save uploaded image to a temp file
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, vehicle_photo.filename or "upload.jpg")
    
    try:
        with open(temp_path, "wb") as f:
            content = await vehicle_photo.read()
            f.write(content)
        logger.info(f"Saved uploaded image to {temp_path} ({len(content)} bytes)")
    except Exception as e:
        logger.error(f"Failed to save uploaded image: {e}")
        raise HTTPException(status_code=400, detail="Failed to process uploaded image")
    
    # Initialize the LangGraph State
    initial_state = {
        "customer_name": customer_name,
        "vehicle_registration_no": vehicle_registration_no,
        "vehicle_photo_path": temp_path,
        "damage_description": damage_description,
        "claim_type": claim_type,
        "repair_estimate": repair_estimate,
        
        # Initialize defaults
        "detected_plate_text": "",
        "plate_verified": False,
        "plate_match_score": 0.0,
        "insurance_type": "",
        "policy_valid": False,
        "name_verified": False,
        "name_match_score": 0.0,
        "policy_holder_name": "",
        "idv": 0.0,
        "vehicle_year": 0,
        "deductible": 0.0,
        "zero_dep_addon": False,
        "vit_labels": [],
        "cross_match_score": 0.0,
        "depreciation_applied": 0.0,
        "idv_approved_amount": 0.0,
        "idv_assessment": "",
        "estimate_fair_range": "",
        "estimate_inflated": False,
        "estimate_warning": "",
        "decision": "Pending",
        "reasoning": "",
        "final_response": ""
    }

    try:
        logger.info(f"Invoking claim graph for: {vehicle_registration_no}")
        final_state = claim_graph_app.invoke(initial_state)
        logger.info(f"Graph completed with decision: {final_state.get('decision')}")
        return final_state
        
    except Exception as e:
        logger.error(f"Error processing claim: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Clean up temp file
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.post("/chat/stream")
async def chat_policy_stream(request: ChatRequest):
    """Local RAG pipeline streaming its thought process before the final answer"""
    logger.info(f"User Question Stream: {request.question}")
    
    async def event_generator():
        try:
            # 1. Yield Thinking State
            yield json.dumps({"type": "status", "message": "🤔 Thinking..."})
            await asyncio.sleep(0.8) # UI effect
            
            # 2. Yield Analyzing State
            yield json.dumps({"type": "status", "message": "🔍 Exploring RAG Vector space..."})
            await asyncio.sleep(0.8) # UI effect
            
            # 3. Synchronous execution in background
            loop = asyncio.get_event_loop()
            answer = await loop.run_in_executor(None, RAGService.query_policy, request.question)
            
            # 4. Yield Final Answer
            yield json.dumps({"type": "answer", "message": answer})
            
        except Exception as e:
            logger.error(f"Chat stream failed: {e}")
            yield json.dumps({"type": "error", "message": str(e)})

    return EventSourceResponse(event_generator())


# --- Frontend Static Serving ---

# Ensure static directory exists
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
async def root():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "API is running. Use the React frontend at http://localhost:5173/"}
