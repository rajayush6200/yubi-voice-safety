"""Unified CLI for seeding sample data, running evaluations, and launching the API server."""

import argparse
import json
import uuid
from pathlib import Path

from backend.app.database.session import SessionLocal, init_db
from backend.app.policies.loader import sync_policies_to_db
from backend.app.schemas.schemas import ConversationIngestRequest
from backend.app.services.evaluation_service import ingest_conversation, process_evaluation


def cmd_seed(sample_file: str) -> None:
    init_db()
    db = SessionLocal()
    try:
        sync_policies_to_db(db)
        path = Path(sample_file)
        data = json.loads(path.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data.get("conversations", [])
        processed = 0
        duplicates = 0
        for raw in items:
            req = ConversationIngestRequest.model_validate(raw)
            _conv, ev, is_dup = ingest_conversation(
                db, req, correlation_id=str(uuid.uuid4()), actor="cli_seed"
            )
            if is_dup:
                duplicates += 1
            elif ev.status != "completed":
                process_evaluation(db, ev.id)
                processed += 1
        print(f"Seed complete: {processed} evaluated, {duplicates} duplicates skipped.")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Yubi Voice Safety CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    seed_p = sub.add_parser("seed", help="Seed and evaluate sample conversations")
    seed_p.add_argument(
        "--file",
        default="sample_data/sample_conversations.json",
        help="Path to sample JSON dataset",
    )

    args = parser.parse_args()
    if args.command == "seed":
        cmd_seed(args.file)


if __name__ == "__main__":
    main()
