from fasthtml.common import *
import pandas as pd
import json

class Annotation:
    question_id: int
    question: str
    agent_answer: str
    tool: str
    tool_input_args: str
    tool_output: str
    correctness: bool
    correctness_notes: str
    completeness: bool
    completeness_notes: str
    error_type: str
    sop_category: str
    latency: float
    human_reviewer: str

db = Database('eval.db')

def rebuild_annotations_table():
    # Drop the old table if it exists (removes old PK `input_id`)
    db.execute("DROP TABLE IF EXISTS annotation")
    # Create fresh table; no transform needed
    db.annotations = db.create(Annotation, pk='question_id', transform=False)

def ensure_annotations_table():
    """Bind db.annotations to the existing table or create it if missing."""
    if hasattr(db, "annotations"):
        return db.annotations
    try:
        # If the table already exists, bind to it
        db.annotations = db['annotation']
    except Exception:
        # Otherwise create it (no transform to avoid PK drop issues)
        db.annotations = db.create(Annotation, pk='question_id', transform=False)
    return db.annotations

def populate_annotations():
    rebuild_annotations_table()

    df = pd.read_csv("annotations_airnz.csv")
    # Safer than eval(); if the column is JSON, parse it
    def parse_output(x):
        try:
            return json.loads(x)
        except Exception:
            return x

    for _, row in df.iterrows():
        out = parse_output(row.get('output', ''))
        # If `output` was a list and you want 1 row per item, loop it:
        if isinstance(out, list):
            for item in out:
                db.annotations.insert(Annotation(
                    question_id=int(row['question_id']),
                    question=row['question'],
                    agent_answer=row['agent_answer'],
                    tool=row['tool'],
                    tool_input_args=row['tool_input_args'],
                    tool_output=json.dumps(item),
                    correctness=bool(row['correctness']),
                    correctness_notes=row['correctness_notes'],
                    completeness=bool(row['completeness']),
                    completeness_notes=row['completeness_notes'],
                    error_type=row['error_type'],
                    sop_category=row.get('sop_category'),
                    latency=float(row.get('latency', 0) or 0),
                    human_reviewer=row.get('human_reviewer'),
                ))
        else:
            db.annotations.insert(Annotation(
                question_id=int(row['question_id']),
                question=row['question'],
                agent_answer=row['agent_answer'],
                tool=row['tool'],
                tool_input_args=row['tool_input_args'],
                tool_output=str(out),
                correctness=bool(row['correctness']),
                correctness_notes=row['correctness_notes'],
                completeness=bool(row['completeness']),
                completeness_notes=row['completeness_notes'],
                error_type=row['error_type'],
                sop_category=row.get('sop_category'),
                latency=float(row.get('latency', 0) or 0),
                human_reviewer=row.get('human_reviewer'),
            ))

if __name__ == "__main__":
    populate_annotations()