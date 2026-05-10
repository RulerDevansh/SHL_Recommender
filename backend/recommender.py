import json
import logging
import os
import pandas as pd
import numpy as np
import httpx
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CatalogProcessor:
    def __init__(self, catalog_url: str, model_name: str = 'all-MiniLM-L6-v2'):
        self.catalog_url = catalog_url
        self.model = SentenceTransformer(model_name)
        self.catalog_data: List[Dict[str, Any]] = []
        self.df: pd.DataFrame = pd.DataFrame()
        self.embeddings: Optional[np.ndarray] = None

    async def load_catalog(self):
        logger.info(f"Fetching catalog from {self.catalog_url}")
        async with httpx.AsyncClient() as client:
            response = await client.get(self.catalog_url)
            response.raise_for_status()
            self.catalog_data = json.loads(response.text, strict=False)
        
        self.df = pd.DataFrame(self.catalog_data)
        logger.info(f"Loaded {len(self.df)} items from catalog")
        self._prepare_embeddings()

    def _prepare_embeddings(self):
        logger.info("Generating embeddings for catalog items...")
        # Combine relevant fields for embedding
        # We'll use Name (weighted), Description, Keys, and Job Levels
        texts = self.df.apply(
            lambda x: f"Name: {x['name']}. Name: {x['name']}. Name: {x['name']}. Description: {x['description']}. Keys: {', '.join(x['keys'])}. Job Levels: {', '.join(x['job_levels'])}",
            axis=1
        ).tolist()
        
        self.embeddings = self.model.encode(texts, show_progress_bar=False)
        logger.info("Embeddings generated successfully.")

    def search(self, query: str, top_k: int = 10, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []
            
        if self.embeddings is None or self.df.empty:
            logger.error("Embeddings or data not available.")
            return []

        logger.info(f"Performing search for query: '{query}'")
        try:
            query_embedding = self.model.encode([query])
            similarities = np.dot(self.embeddings, query_embedding.T).flatten()
            
            # Add similarities to a copy of the dataframe
            results_df = self.df.copy()
            results_df['similarity'] = similarities
            
            # Apply filters if any
            if filters:
                for key, value in filters.items():
                    if not value:
                        continue
                    if key == 'job_level':
                        results_df = results_df[results_df['job_levels'].apply(
                            lambda x: any(str(value).lower() in str(lvl).lower() for lvl in x) if isinstance(x, list) else False
                        )]
                    elif key == 'domain':
                        results_df = results_df[results_df['keys'].apply(
                            lambda x: any(str(value).lower() in str(k).lower() for k in x) if isinstance(x, list) else False
                        )]

            if results_df.empty:
                logger.info("No items matched filters, returning top semantic matches without filters")
                # Fallback to unfiltered results if filters are too restrictive
                results_df = self.df.copy()
                results_df['similarity'] = similarities

            # Sort by similarity
            results_df = results_df.sort_values(by='similarity', ascending=False)
            
            # Return top K
            top_results = results_df.head(top_k).to_dict(orient='records')
            
            # Format for API
            formatted_results = []
            for res in top_results:
                formatted_results.append({
                    "name": res.get('name', 'Unknown Assessment'),
                    "url": res.get('link', '#'),
                    "test_type": self._map_test_type(res.get('keys', []))
                })
            return formatted_results
        except Exception as e:
            logger.error(f"Error in search: {e}")
            return []

    def _map_test_type(self, keys: Any) -> str:
        if not isinstance(keys, list):
            return "O"
            
        # Heuristic mapping based on keys (Single letters as per screenshot example)
        if "Personality & Behavior" in keys:
            return "P"
        if "Ability & Aptitude" in keys:
            return "A"
        if "Knowledge & Skills" in keys:
            return "K"
        if "Simulations" in keys:
            return "S"
        return "O"

    def get_item_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        if self.df.empty:
            return None
        item = self.df[self.df['name'] == name]
        if not item.empty:
            return item.iloc[0].to_dict()
        return None
