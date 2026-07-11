from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from dotenv import load_dotenv


def save_analysis_history(results: list[dict[str, Any]]) -> tuple[bool, str]:
    """Save uploaded resume analysis history to MongoDB when configured."""
    load_dotenv()
    mongo_uri = os.getenv("MONGODB_URI")
    database_name = os.getenv("MONGODB_DATABASE", "hr_resume_helper")
    collection_name = os.getenv("MONGODB_COLLECTION", "analysis_history")
    if not mongo_uri:
        return False, "MongoDB is not configured."

    try:
        from pymongo import MongoClient
    except ImportError:
        return False, "pymongo is not installed."

    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=3000)
        client.admin.command("ping")
        collection = client[database_name][collection_name]
        documents = []
        for item in results:
            document = dict(item)
            document["created_at"] = datetime.now()
            document["candidate_name"] = item.get("candidate_name")
            document["file_name"] = item.get("file_name")
            document["score"] = int(item.get("score", 0))
            document["recommendation"] = item.get("recommendation")
            document["model_used"] = item.get("model_used") or item.get("analysis_mode")
            documents.append(document)

        if documents:
            collection.insert_many(documents)
        client.close()
        return True, "Analysis history saved to MongoDB."
    except Exception as exc:
        return False, f"MongoDB save skipped: {str(exc)[:180]}"
