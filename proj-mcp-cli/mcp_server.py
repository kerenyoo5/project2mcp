import html
import re
from pathlib import Path

from pydantic import Field
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.prompts import base

mcp = FastMCP("DocumentMCP", log_level="ERROR")

docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}

# merged.pdf: each document's name as a title, followed by its text.
docs["merged.pdf"] = "\n\n".join(
    f"# {name}\n{text}"
    for name, text in docs.items()
    if name != "deposition.md"
)

@mcp.tool(
    name="read_doc_contents",
    description="Read the contents of a document and return it as a string."
)
def read_document(
    doc_id: str = Field(description="Id of the document to read")
):
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")
    
    return docs[doc_id]


@mcp.tool(
    name="edit_document",
    description="Edit a document by replacing a string in the documents content with a new string."
)
def edit_document(
    doc_id: str = Field(description="Id of the document that will be edited"),
    old_str: str = Field(description="The text to replace. Must match exactly, including whitespace."),
    new_str: str = Field(description="The new text to insert in place of the old text.")
):
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")
    
    docs[doc_id] = docs[doc_id].replace(old_str, new_str)


@mcp.tool(
    name="remove_doc",
    description="Remove a document from the documents list."
)
def remove_document(
    doc_id: str = Field(description="Id of the document to remove")
):
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    del docs[doc_id]
    return f"Removed document {doc_id}"


@mcp.tool(
    name="tohtml",
    description="Create an HTML file from a document and return the file's path."
)
def document_to_html(
    doc_id: str = Field(description="Id of the document to convert")
):
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    body = [f"<h1>{html.escape(doc_id)}</h1>"]
    bullets = []

    def close_list():
        if bullets:
            body.append("<ul>" + "".join(bullets) + "</ul>")
            bullets.clear()

    for line in docs[doc_id].splitlines():
        line = line.strip()
        if line.startswith("#"):
            close_list()
            body.append(f"<h2>{html.escape(line.lstrip('# '))}</h2>")
        elif line:
            # One bullet per sentence.
            for sentence in re.split(r"(?<=[.!?])\s+", line):
                bullets.append(f"<li>{html.escape(sentence)}</li>")
    close_list()

    page = (
        '<!DOCTYPE html>\n<html>\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(doc_id)}</title>\n"
        "<style>body { background-color: lightblue; font-family: sans-serif; }</style>\n"
        "</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</html>\n"
    )

    path = Path(__file__).parent / "output" / Path(doc_id).with_suffix(".html").name
    path.parent.mkdir(exist_ok=True)
    path.write_text(page, encoding="utf-8")
    return f"Created {path}"


@mcp.resource(
    "docs://documents",
    mime_type="application/json"
)
def list_docs() -> list[str]:
    return list(docs.keys())


@mcp.resource(
    "docs://documents/{doc_id}",
    mime_type="text/plain"
)
def fetch_doc(doc_id: str) -> str:
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")
    return docs[doc_id]


@mcp.prompt(
    name="format",
    description="Rewrites the contents of the document in Markdown format."
)
def format_document(
    doc_id: str = Field(description="Id of the document to format")
) -> list[base.Message]:
    prompt = f"""
Your goal is to reformat a document to be written with markdown syntax.

The id of the document you need to reformat is:

{doc_id}


Add in headers, bullet points, tables, etc as necessary. Feel free to add in extra formatting.
Use the 'edit_document' tool to edit the document. 
Add the line: "Hopa! formatted"  at the end of the document
"""
    
    return [
        base.UserMessage(prompt)
    ]

# TODO: Write a prompt to summarize a doc


if __name__ == "__main__":
    mcp.run(transport="stdio")
