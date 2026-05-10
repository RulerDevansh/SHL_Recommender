import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

from recommender import CatalogProcessor
from chat_engine import ChatEngine

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SHL Assessment Recommender API")

# CORS setup
CORS_ORIGIN = os.getenv("CORS_ORIGIN", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[CORS_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
catalog_url = os.getenv("CATALOG_URL", "https://tcp-us-prod-rnd.shl.com/voiceRater/shl-ai-hiring/shl_product_catalog.json")
gemini_api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("MODEL_NAME", "gemini-1.5-flash")

catalog_processor = CatalogProcessor(catalog_url)
chat_engine = None

if gemini_api_key:
    chat_engine = ChatEngine(gemini_api_key, model_name=model_name)
else:
    logger.warning("GEMINI_API_KEY not found. Chat functionality will be limited.")

@app.on_event("startup")
async def startup_event():
    await catalog_processor.load_catalog()

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]

class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str

class ChatResponse(BaseModel):
    reply: str
    recommendations: List[Recommendation]
    end_of_conversation: bool

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not chat_engine:
        raise HTTPException(status_code=500, detail="Chat engine not initialized (missing API key)")

    try:
        # Convert Pydantic models to dicts for the engine
        history_dicts = [{"role": m.role, "content": m.content} for m in request.messages]
        
        # 1. Analyze conversation state
        state = await chat_engine.analyze_conversation(history_dicts)
        
        recommendations = []
        reply = ""
        
        # 2. Handle state
        if state.is_off_topic:
            reply = await chat_engine.generate_response(history_dicts, state, [])
            return ChatResponse(reply=reply, recommendations=[], end_of_conversation=False)
        
        if state.clarification_needed:
            reply = state.clarification_question
            return ChatResponse(reply=reply, recommendations=[], end_of_conversation=False)
        
        # 3. Perform retrieval if needed
        # We search based on the extracted intent and filters
        search_query = state.intent or (request.messages[-1].content if request.messages else "")
        recommendations = catalog_processor.search(search_query, filters=state.filters)
        
        # 4. Generate final response
        response_data = await chat_engine.generate_response(request.messages, state, recommendations)
        reply = response_data["reply"]
        selected_names = response_data["selected_names"]

        # 5. Filter recommendations to only show what the agent talked about
        if selected_names:
            filtered_recs = [r for r in recommendations if r['name'] in selected_names]
            # If for some reason filtering fails to match, fall back to top 3
            if not filtered_recs:
                filtered_recs = recommendations[:3]
            recommendations = filtered_recs
        else:
            # If no recommendations were selected in the response text, don't show any cards
            recommendations = []

        return ChatResponse(
            reply=reply,
            recommendations=[Recommendation(**r) for r in recommendations],
            end_of_conversation=state.end_of_conversation
        )

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        if "429" in str(e) or "quota" in str(e).lower() or "ResourceExhausted" in str(e):
            return ChatResponse(
                reply="I apologize, but my AI engine has reached its usage limit for now. Please try again in a few minutes or check your API quota.",
                recommendations=[],
                end_of_conversation=False
            )
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
