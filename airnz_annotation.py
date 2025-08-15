# airnz_annotation.py
from fasthtml.common import *
from monsterui.all import *
from db import db, Annotation, ensure_annotations_table

# Make sure db.annotations is bound
ensure_annotations_table()

# ---------- Styling ----------
GRID_CSS = Style("""
table.grid-table { border-collapse: collapse; width: 100%; }
.grid-table th, .grid-table td { border: 1px solid #e5e7eb; padding: .5rem; vertical-align: top; }
.grid-table th { background-color: #f8fafc; font-weight: 600; }

/* Simple tabs */
.tabbar { display:flex; gap:.5rem; border-bottom:1px solid #e5e7eb; margin-bottom:1rem; }
.tabbar a { padding:.5rem .75rem; border-radius:.5rem .5rem 0 0; text-decoration:none; color:#374151; }
.tabbar a.active { background:#eef2ff; color:#1d4ed8; border:1px solid #e5e7eb; border-bottom-color:#eef2ff; }
""")

LOGO_SRC = "https://p-airnz.com/cms/assets/Common-Assets/Logos/airnz-logo-wordmark-3778-800x800-noexp__ScaleMaxWidthWzMwMF0.png" 
Img(
    src=LOGO_SRC,
    alt="Air New Zealand",
    cls="h-[120px] w-auto object-contain drop-shadow-sm"
)

hdrs = Theme.blue.headers()
hdrs.append(GRID_CSS)
app, rt = fast_app(hdrs=hdrs)

# ---------- Helpers ----------
def _truncate(s: str | None, n: int = 80) -> str:
    if not s: return ""
    return s if len(s) <= n else s[:n] + "…"

def _boolean_cell(question_id: int, field: str):
    ann = db.annotations[question_id]
    current = ann.get(field)
    cid = f"cell-{field}-{question_id}"

    def btn(label: str, val: bool):
        active = (current is not None and current == val)
        return Button(
            label,
            hx_post=set_boolean.to(question_id=question_id, field=field, value="true" if val else "false"),
            hx_target=f"#{cid}",
            hx_swap="outerHTML",
            cls=ButtonT.primary if active else ButtonT.secondary,
            submit=False,
        )

    return DivLAligned(btn("Pass", True), btn("Fail", False), id=cid)

def _text_cell(question_id: int, field: str):
    ann = db.annotations[question_id]
    val = ann.get(field) or ""
    cid = f"cell-{field}-{question_id}"
    return Div(
        Div(_truncate(str(val), 100), cls="text-sm text-gray-700"),
        Button(
            "Edit",
            hx_get=edit_text.to(question_id=question_id, field=field),
            hx_target=f"#{cid}",
            hx_swap="outerHTML",
            cls=ButtonT.secondary,
            submit=False,
        ),
        id=cid
    )

def _edit_text_cell(question_id: int, field: str):
    ann = db.annotations[question_id]
    val = ann.get(field) or ""
    cid = f"cell-{field}-{question_id}"

    is_short = field in {"error_type", "sop_category", "human_reviewer"}
    editor = (
        Input(name="value", value=str(val), cls="w-full h-10")
        if is_short else
        Textarea(name="value", rows=10, cls="w-full h-48 resize-y whitespace-pre-wrap")(str(val))
    )

    return Div(
        Form(
            Div(editor, cls="w-[48rem] max-w-[85vw]"),
            DivRAligned(
                Button("Save", type="submit",
                       hx_post=save_text.to(question_id=question_id, field=field),
                       hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.primary),
                Button("Cancel",
                       hx_get=render_text.to(question_id=question_id, field=field),
                       hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary),
                cls="mt-2 space-x-2"
            ),
            cls="p-3 rounded-lg border border-gray-200 bg-gray-50"
        ),
        id=cid,
        cls="min-w-[40rem] max-w-[90vw]"
    )

# Expandable cells
EXPANDABLE_FIELDS = {"correctness_notes", "completeness_notes"}

def _expandable_text_cell(question_id: int, field: str, expanded: bool = False):
    ann = db.annotations[question_id]
    val = ann.get(field) or ""
    cid = f"cell-{field}-{question_id}"

    if expanded:
        return Div(
            Pre(str(val), cls="whitespace-pre-wrap break-words"),
            DivLAligned(
                Button("Collapse",
                       hx_get=collapse_text.to(question_id=question_id, field=field),
                       hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary, submit=False),
                Button("Edit",
                       hx_get=edit_text.to(question_id=question_id, field=field),
                       hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary, submit=False),
                cls="mt-1 space-x-2"
            ),
            id=cid, cls="min-w-[40rem] max-w-[90vw]"
        )
    else:
        preview = _truncate(str(val), 100)
        return Div(
            Div(preview, cls="text-sm text-gray-700"),
            DivLAligned(
                Button("Expand",
                       hx_get=expand_text.to(question_id=question_id, field=field),
                       hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary, submit=False),
                Button("Edit",
                       hx_get=edit_text.to(question_id=question_id, field=field),
                       hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary, submit=False),
                cls="mt-1 space-x-2"
            ),
            id=cid, cls="min-w-[28rem]"
        )

def _answer_cell(question_id: int, expanded: bool = False):
    ann = db.annotations[question_id]
    text = ann.get("agent_answer") or ""
    cid = f"cell-answer-{question_id}"

    if expanded:
        return Div(
            Div(render_md(text), cls="prose max-w-none"),
            Button("Collapse",
                   hx_get=collapse_answer.to(question_id=question_id),
                   hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary, submit=False),
            id=cid
        )
    else:
        preview = _truncate(text, 120)
        return Div(
            Div(preview, cls="text-sm text-gray-700"),
            Button("Expand",
                   hx_get=expand_answer.to(question_id=question_id),
                   hx_target=f"#{cid}", hx_swap="outerHTML", cls=ButtonT.secondary, submit=False),
            id=cid
        )

# ---------- Layout with Tabs ----------
def tabs(active: str):
    return Div(
        A("Single turn conversation", href=single.to(), cls="active" if active=="single" else ""),
        A("Multi turn conversation",  href=multi.to(),  cls="active" if active=="multi"  else ""),
        cls="tabbar", role="tablist"
    )

def layout(active: str, content):
    return Container(
        # Top bar with title (left) and logo (right)
        Div(
            H1("AirNZ Oscar Annotation App", cls="text-2xl font-semibold"),
            A(
                Img(
                    src=LOGO_SRC,
                    alt="Air New Zealand",
                    cls="h-10 w-auto object-contain drop-shadow-sm"
                ),
                href=single.to(),  # click logo -> home
                cls="shrink-0"
            ),
            cls="flex items-center justify-between mb-3"
        ),
        tabs(active),
        content
    )

# ---------- Page content builders ----------
def single_turn_content():
    rows = list(db.annotations.rows_where())
    body = []
    for r in rows:
        qid = r["question_id"]
        body.append({
            "ID": qid,
            "Question": _truncate(r.get("question"), 120),
            "Agent Answer": _answer_cell(qid, expanded=False),
            "Correctness": _boolean_cell(qid, "correctness"),
            "Completeness": _boolean_cell(qid, "completeness"),
            "Correctness Notes": _expandable_text_cell(qid, "correctness_notes", expanded=False),
            "Completeness Notes": _expandable_text_cell(qid, "completeness_notes", expanded=False),
            "Error Type": _text_cell(qid, "error_type"),
            "SOP Category": _text_cell(qid, "sop_category"),
            "Human Reviewer": _text_cell(qid, "human_reviewer"),
        })
    return Div(
        P("Pass/Fail for booleans. Expand/Collapse to view long notes. Edit to update values."),
        Div(
            TableFromDicts(
                ["ID","Question","Agent Answer","Correctness","Completeness",
                 "Correctness Notes","Completeness Notes","Error Type","SOP Category","Human Reviewer"],
                body,
                cls="grid-table text-sm"
            ),
            cls="overflow-x-auto"
        )
    )

def multi_turn_content():
    # Placeholder skeleton — replace with your multi-turn UI later
    return Card(
        H3("Multi turn conversation"),
        P("Design your multi-turn evaluation workflow here (conversation threads, steps, rollups, etc.)."),
        P("This is a placeholder tab; the Single turn tab remains fully functional.")
    )

# ---------- Routes ----------
@rt("/")          # default -> single
def home():
    return layout("single", single_turn_content())

@rt
def single():
    return layout("single", single_turn_content())

@rt
def multi():
    return layout("multi", multi_turn_content())

# Expand/collapse handlers (Agent Answer + Notes)
@rt
def expand_answer(question_id: int):
    return _answer_cell(question_id, expanded=True)

@rt
def collapse_answer(question_id: int):
    return _answer_cell(question_id, expanded=False)

@rt
def expand_text(question_id: int, field: str):
    if field not in EXPANDABLE_FIELDS: return Small("Invalid expandable field")
    return _expandable_text_cell(question_id, field, expanded=True)

@rt
def collapse_text(question_id: int, field: str):
    if field not in EXPANDABLE_FIELDS: return Small("Invalid expandable field")
    return _expandable_text_cell(question_id, field, expanded=False)

# Boolean + Text editors
@rt
def set_boolean(question_id: int, field: str, value: str):
    if field not in {"correctness", "completeness"}: return Small("Invalid boolean field")
    v = value.lower() in {"true","1","yes","pass"}
    db.annotations.update({"question_id": question_id, field: v})
    return _boolean_cell(question_id, field)

ALLOWED_TEXT_FIELDS = {"correctness_notes", "completeness_notes", "error_type", "sop_category", "human_reviewer"}

@rt
def edit_text(question_id: int, field: str):
    if field not in ALLOWED_TEXT_FIELDS: return Small("Invalid text field")
    return _edit_text_cell(question_id, field)

@rt
def save_text(question_id: int, field: str, value: str):
    if field not in ALLOWED_TEXT_FIELDS: return Small("Invalid text field")
    db.annotations.update({"question_id": question_id, field: value})
    if field in EXPANDABLE_FIELDS:
        return _expandable_text_cell(question_id, field, expanded=False)
    else:
        return _text_cell(question_id, field)

@rt
def render_text(question_id: int, field: str):
    if field not in ALLOWED_TEXT_FIELDS: return Small("Invalid text field")
    if field in EXPANDABLE_FIELDS:
        return _expandable_text_cell(question_id, field, expanded=False)
    else:
        return _text_cell(question_id, field)

serve()