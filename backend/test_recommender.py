import pytest
import asyncio
from recommender import CatalogProcessor

@pytest.fixture
def catalog_url():
    return "https://tcp-us-prod-rnd.shl.com/voiceRater/shl-ai-hiring/shl_product_catalog.json"

@pytest.mark.asyncio
async def test_catalog_loading(catalog_url):
    processor = CatalogProcessor(catalog_url)
    await processor.load_catalog()
    assert len(processor.df) > 0
    assert processor.embeddings is not None

@pytest.mark.asyncio
async def test_search_results(catalog_url):
    processor = CatalogProcessor(catalog_url)
    await processor.load_catalog()
    
    results = processor.search("senior leadership personality test", top_k=3)
    assert len(results) <= 3
    assert all("name" in r for r in results)
    assert all("url" in r for r in results)
    assert all("test_type" in r for r in results)

@pytest.mark.asyncio
async def test_hallucination_prevention(catalog_url):
    processor = CatalogProcessor(catalog_url)
    await processor.load_catalog()
    
    # Search for something completely random
    results = processor.search("how to bake a cake", top_k=1)
    # Even if it returns something due to similarity, it must be from the catalog
    for r in results:
        # Verify the name exists in the catalog
        assert any(processor.df['name'] == r['name'])
