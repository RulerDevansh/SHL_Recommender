import httpx
import time
import asyncio
import json

BASE_URL = "http://localhost:8000"

async def test_health():
    start_time = time.time()
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/health")
            duration = time.time() - start_time
            print(f"Health Check: {response.status_code} in {duration:.2f}s")
            return duration
        except Exception as e:
            print(f"Health Check failed: {e}")
            return None

async def test_chat_performance(query: str):
    payload = {
        "history": [{"role": "user", "content": query}]
    }
    start_time = time.time()
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(f"{BASE_URL}/chat", json=payload)
            duration = time.time() - start_time
            if response.status_code == 200:
                data = response.json()
                print(f"Chat Query: '{query}'")
                print(f"Response received in {duration:.2f}s")
                print(f"Recommendations count: {len(data['recommendations'])}")
                return duration
            else:
                print(f"Chat failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"Chat request failed: {e}")
            return None

async def main():
    print("--- Performance Test ---")
    
    # Wait for service to be up
    for _ in range(30):
        if await test_health():
            break
        print("Waiting for server to start...")
        await asyncio.sleep(2)
    else:
        print("Server failed to start within timeout.")
        return

    queries = [
        "I need a leadership assessment for a CEO role.",
        "Can you compare OPQ32r and OPQ Leadership Report?",
        "Do you have anything for entry-level sales?"
    ]

    total_duration = 0
    count = 0
    for q in queries:
        duration = await test_chat_performance(q)
        if duration:
            total_duration += duration
            count += 1
        await asyncio.sleep(1) # Small gap between queries

    if count > 0:
        avg = total_duration / count
        print(f"\nAverage Response Time: {avg:.2f}s")
    else:
        print("\nNo successful queries to measure.")

if __name__ == "__main__":
    asyncio.run(main())
