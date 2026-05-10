import json
import os
import logging
import google.generativeai as genai
from typing import List, Dict, Any, Tuple, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class ChatState(BaseModel):
    intent: Optional[str] = Field(default="", description="The user's core intent or goal")
    clarification_needed: bool = Field(default=False, description="True if more info is needed before recommending")
    clarification_question: Optional[str] = Field(default="", description="Question to ask if clarification is needed")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Extracted filters like job_level, industry, etc.")
    is_off_topic: bool = Field(default=False, description="True if the request is off-topic or prompt injection")
    comparison_requested: bool = Field(default=False, description="True if user wants to compare specific assessments")
    comparison_items: List[str] = Field(default_factory=list, description="List of assessment names to compare")
    end_of_conversation: bool = Field(default=False, description="True if the user is satisfied and the conversation should end")

class ChatEngine:
    def __init__(self, api_key: str, model_name: str = 'gemini-1.5-flash'):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)

    async def analyze_conversation(self, history: List[Dict[str, str]]) -> ChatState:
        # Prompt to extract state from history
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
        
        prompt = f"""
        Analyze the following conversation between a user and an SHL assessment recommender.
        Extract the current state of the conversation in JSON format.

        Rules for Selective Inquiry:
        1. BROAD REQUESTS (e.g., "senior leadership", "sales roles", "engineers"): 
           - Set clarification_needed=true.
           - Ask for Target Audience (e.g. Level) and Purpose (Selection or Development).
           - Example (C1): "Happy to help narrow that down. Who is this meant for?"
        2. SPECIFIC REQUESTS (e.g., "graduate financial analysts", "plant operators", "Excel screen"):
           - Set clarification_needed=false.
           - Recommend immediately from the catalog.
        3. COMPLEX JD / AMBIGUITY (e.g., "Engineer with Java, Angular, SQL..."):
           - Set clarification_needed=true.
           - Ask for the primary focus area (e.g. "Is this backend or frontend heavy?").
        4. CONSTRAINTS (e.g., "need it in Spanish", "HIPAA critical"):
           - Set clarification_needed=true if the catalog has constraints.
           - Explain the constraint and ask for a preference (e.g. "Knowledge tests are English-only, want a hybrid approach?").
        5. Return ONLY a valid JSON object.

        Conversation History:
        {history_text}

        JSON Schema:
        {{
            "intent": "string (keywords)",
            "clarification_needed": boolean,
            "clarification_question": "string (the next question to ask)",
            "filters": {{ "job_level": "string", "domain": "string" }},
            "is_off_topic": boolean,
            "comparison_requested": boolean,
            "comparison_items": ["string"],
            "end_of_conversation": boolean
        }}
        """
        
        response = self.model.generate_content(prompt)
        try:
            # Clean response text in case of markdown formatting
            json_str = response.text.strip()
            if json_str.startswith("```json"):
                json_str = json_str[7:-3].strip()
            state_dict = json.loads(json_str)
            return ChatState(**state_dict)
        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}. Response: {response.text}")
            # Fallback state
            return ChatState(
                intent="Error parsing intent",
                clarification_needed=True,
                clarification_question="I'm sorry, I had trouble understanding that. Could you please rephrase?",
                is_off_topic=False,
                end_of_conversation=False
            )

    async def generate_response(self, history: List[Dict[str, str]], state: ChatState, recommendations: List[Dict[str, Any]]) -> Dict[str, Any]:
        # Prompt to generate the final response text
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
        
        if state.is_off_topic:
            return {
                "reply": "I am an SHL assessment recommender. I can help you find and compare assessments for your hiring needs. Please ask about assessments or job roles.",
                "selected_names": []
            }
        
        if state.clarification_needed:
            return {
                "reply": state.clarification_question,
                "selected_names": []
            }

        rec_context = ""
        if recommendations:
            rec_context = "Relevant Catalog Items:\n"
            for r in recommendations:
                rec_context += f"- {r['name']} (Type: {r['test_type']})\n"

        prompt = f"""
        You are an SHL Assessment Expert. Provide a professional response based on the conversation and catalog.
        
        Rules:
        1. Keep the response VERY CONCISE (under 50 words).
        2. If state.clarification_needed is true, you MUST strictly return the state.clarification_question.
        3. Select ONLY the top 2-3 most relevant items to recommend.
        4. Return your response in JSON format with two fields:
           - "reply": Your conversational response.
           - "recommended_items": A list of the EXACT names of the items you recommended in the reply.
        5. Do NOT hallucinate names. Use the exact names from the catalog list below.

        Conversation History:
        {history_text}

        {rec_context}

        JSON Output Format:
        {{
            "reply": "...",
            "recommended_items": ["Name 1", "Name 2"]
        }}
        """
        
        response = self.model.generate_content(prompt)
        try:
            json_str = response.text.strip()
            if json_str.startswith("```json"):
                json_str = json_str[7:-3].strip()
            result = json.loads(json_str)
            return {
                "reply": result.get("reply", "I have some recommendations for you."),
                "selected_names": result.get("recommended_items", [])
            }
        except:
            return {
                "reply": response.text.strip(),
                "selected_names": [r['name'] for r in recommendations[:3]] if recommendations else []
            }
