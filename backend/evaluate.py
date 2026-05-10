import os
import re
import asyncio
import json
import logging
from typing import List, Dict, Any
from recommender import CatalogProcessor
from chat_engine import ChatEngine
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

load_dotenv()

class Evaluator:
    def __init__(self, catalog_url: str, gemini_api_key: str, model_name: str):
        self.catalog_processor = CatalogProcessor(catalog_url)
        self.chat_engine = ChatEngine(gemini_api_key, model_name=model_name)
        self.conversations_path = "/mnt/1472243E722426C8/programming/Hacathon/SHL/sample_conversations/GenAI_SampleConversations"

    async def initialize(self):
        await self.catalog_processor.load_catalog()

    def parse_conversation(self, file_path: str) -> Dict[str, Any]:
        with open(file_path, 'r') as f:
            content = f.read()

        # Extract user turns
        user_turns = re.findall(r"\*\*User\*\*\n\n> (.*?)\n", content)
        
        # Extract expected recommendations from the final turn
        # Looking for the table in the final turn
        final_turn_match = re.split(r"### Turn \d+", content)[-1]
        expected_names = re.findall(r"\| \d+ \| (.*?) \|", final_turn_match)
        
        # Clean up names (remove bold, extra spaces)
        expected_names = [name.strip().replace("**", "") for name in expected_names if name.strip()]
        
        return {
            "file": os.path.basename(file_path),
            "turns": user_turns,
            "expected": expected_names
        }

    async def evaluate_conversation(self, conv_data: Dict[str, Any]) -> float:
        history = []
        final_recommendations = []
        
        print(f"Evaluating {conv_data['file']}...")
        
        for turn_text in conv_data['turns']:
            history.append({"role": "user", "content": turn_text})
            
            # Simulate the chat logic
            state = await self.chat_engine.analyze_conversation(history)
            
            if not state.clarification_needed and not state.is_off_topic:
                search_query = state.intent or turn_text
                recommendations = self.catalog_processor.search(search_query, filters=state.filters)
                final_recommendations = [r['name'] for r in recommendations]
            
            # Generate response to maintain history for next turn if needed
            # (Though in our stateless API, the history is enough)
            # We don't strictly need the assistant reply for retrieval evaluation, 
            # but the trace might have it. We'll just append a dummy for simplicity 
            # if we wanted to follow the exact history, but the trace doesn't give us the assistant's real response 
            # unless we parse it too. Let's just use user turns as history.
        
        # Calculate Recall@10
        expected = set(conv_data['expected'])
        if not expected:
            return 1.0 # No expected items, technically 100% recall?
            
        found = set(final_recommendations)
        intersection = expected.intersection(found)
        recall = len(intersection) / len(expected)
        
        print(f"  Expected: {len(expected)} items")
        print(f"  Found: {len(intersection)} items in top 10")
        print(f"  Recall@10: {recall:.2%}")
        
        return recall

    async def run_evaluation(self):
        await self.initialize()
        
        files = [f for f in os.listdir(self.conversations_path) if f.endswith('.md')]
        recalls = []
        
        for f in sorted(files):
            try:
                conv_data = self.parse_conversation(os.path.join(self.conversations_path, f))
                recall = await self.evaluate_conversation(conv_data)
                recalls.append(recall)
                await asyncio.sleep(5) # Increased sleep to avoid rate limits
            except Exception as e:
                print(f"Failed to evaluate {f}: {e}")
            
        if recalls:
            mean_recall = sum(recalls) / len(recalls)
            print(f"\n{'='*30}")
            print(f"MEAN RECALL@10: {mean_recall:.2%}")
            print(f"{'='*30}")
        else:
            print("\nNo successful evaluations to report.")

if __name__ == "__main__":
    catalog_url = os.getenv("CATALOG_URL")
    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("MODEL_NAME", "gemini-1.5-flash")
    
    evaluator = Evaluator(catalog_url, api_key, model_name)
    asyncio.run(evaluator.run_evaluation())
