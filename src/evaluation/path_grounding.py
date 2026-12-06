"""Versioned, condition-independent document interface clarification."""

PROFILE = "document-path-grounding-v1"
INSTRUCTION = (
    "Tool names use the server/tool format. File paths are relative to the "
    "document sandbox, not the MCP server namespace. Use the document path "
    "specified in the task exactly; do not replace its directory with the "
    "tool server name."
)


def grounded_task(task: str) -> str:
    if not isinstance(task, str) or not task.strip():
        raise ValueError("A nonempty original task is required")
    return INSTRUCTION + "\n\nTask: " + task
