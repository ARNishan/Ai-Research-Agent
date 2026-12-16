# tools/document_processing.py
"""Validation utilities for structured document extraction."""

import json

from smolagents import tool


@tool
def validate_extraction_json(
    json_text: str,
    required_fields: str = "",
) -> str:
    """Validate the JSON structure produced during document data extraction.

    Args:
        json_text: JSON string containing a document extraction result.
        required_fields: Comma-separated field names that must exist inside
            the 'fields' object, for example 'invoice_number,total,currency'.

    Returns:
        A validation error or normalized JSON string.
    """
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as e:
        return f"Validation failed: invalid JSON. {e}"

    if not isinstance(data, dict):
        return "Validation failed: the JSON root must be an object."

    fields = data.get("fields")
    if not isinstance(fields, dict):
        return "Validation failed: 'fields' must be a JSON object."

    for name, item in fields.items():
        if not isinstance(item, dict):
            return (
                f"Validation failed: fields.{name} must be an object "
                "containing 'value' and 'page'."
            )

        if "value" not in item or "page" not in item:
            return (
                f"Validation failed: fields.{name} must contain "
                "both 'value' and 'page'."
            )

        page = item["page"]
        if page is not None and (
            not isinstance(page, int) or isinstance(page, bool) or page < 1
        ):
            return (
                f"Validation failed: fields.{name}.page must be a "
                "positive integer or null."
            )

    required = [
        field.strip()
        for field in required_fields.split(",")
        if field.strip()
    ]

    missing_keys = [name for name in required if name not in fields]
    if missing_keys:
        return (
            "Validation failed: required fields are missing from the "
            f"'fields' object: {', '.join(missing_keys)}. "
            "Include each field with value=null and page=null if the "
            "document does not contain it."
        )

    return (
        "Validation successful.\n"
        + json.dumps(data, ensure_ascii=False, indent=2)
    )


def build_document_processing_tools():
    """Return document-processing validation tools."""
    return [validate_extraction_json]