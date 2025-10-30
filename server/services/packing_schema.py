# JSON Schema definition for the LLM's structured output

PACKING_JSON_SCHEMA = {
    "name": "packing_list_schema",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "summary": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "city": {"type": "string"},
                    "tripLengthDays": {"type": "integer", "minimum": 1},
                    "carryOnOnly": {"type": "boolean"},
                    "notes": {"type": "string"}
                },
                "required": ["city", "tripLengthDays", "carryOnOnly"]
            },
            "categories": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "name": {"type": "string"},
                        "items": {
                            "type": "array",
                            "minItems": 1,
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "properties": {
                                    "name": {"type": "string"},
                                    "quantity": {"type": "integer", "minimum": 0},
                                    "reason": {"type": "string"},
                                    "weatherRef": {"type": "string"}  # e.g., "Day2 rain 6mm" or "AQI Moderate"
                                },
                                "required": ["name", "quantity", "reason"]
                            }
                        }
                    },
                    "required": ["name", "items"]
                }
            },
            "warnings": {
                "type": "array",
                "items": {"type": "string"}
            }
        },
        "required": ["summary", "categories"]
    },
    # (Optional) description sent to the model for extra clarity
    "description": "A packing plan grouped by category with item counts and short reasons tied to forecast and air quality."
}
