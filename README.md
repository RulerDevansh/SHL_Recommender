# SHL Assessment Advisor - AI Intern Assignment

This is my implementation of the SHL AI Assessment Recommender. The goal was to build a chatbot that can help recruiters find the right SHL tests from a huge catalog without having to manually search through everything.

## What I Built
I created a full-stack application where a user can chat with an "SHL Expert." The bot doesn't just guess; it's grounded in the actual SHL product catalog. It can:
- **Clarify**: If you just say "I need a test," it will ask follow-up questions (like who it's for or what the role is) instead of just dumping random links.
- **Recommend**: Once it knows the role (e.g., "Software Developer" or "Graduate Finance Analyst"), it uses semantic search to find the most relevant assessments.
- **Refine**: If you change your mind mid-chat (like adding "also add a personality test"), it updates the list instead of starting over.
- **Compare**: If you ask about the difference between two tests (like OPQ and GSA), it explains it using the catalog data.

## How it Works (Under the Hood)
- **The Brain**: I used **Gemini 2.0 Flash-Lite** (for speed and better quota) to handle the conversation flow. I wrote custom logic to make sure the AI first "analyzes" what you said before it tries to "respond."
- **The Search Engine**: I didn't use a simple keyword search. I used **Semantic Search** with `sentence-transformers`. This means if you search for "Java Coder," it understands that "Python" or "Programming" tests are relevant even if the words don't match exactly. I also weighted the "Name" of the tests more heavily so that the most relevant titles show up first.
- **The UI**: A clean, premium dark mode interface built with React. I made sure the "Top Recommendations" cards on the right side stay perfectly in sync with what the chatbot is talking about.

## How it’s Evaluated
Per the assignment requirements, I focused on three main things:
1. **Schema Compliance**: The API strictly follows the required format (messages, recommendations, etc.) so it can be automatically graded.
2. **Recall@10**: I tested the search engine against the 10 provided conversation traces to make sure the "correct" tests show up in the top results.
3. **Behavioral Probes**: I've fine-tuned the prompts so the bot won't talk about things outside the SHL catalog (no general hiring advice) and will always ask for clarification on broad queries like "Senior Leadership."

## Tech Stack
- **Backend**: FastAPI (Python), Sentence-Transformers (Local Embeddings), Gemini API.
- **Frontend**: React (Vite), Tailwind CSS, Axios.
- **Data**: Scraped SHL Product Catalog (JSON).

## Deployment
Backend is deployed on AWS EC2 (ap-south-1) using Docker at http://13.233.43.146:8000. Frontend is deployed on Vercel at https://shl-recommender-seven.vercel.app.
