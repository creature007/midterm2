"""JSON schemas for OpenAI function calling."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Search the company knowledge base (product manuals, FAQs, "
                "policies, company info) for information relevant to the "
                "user's question. Call this before answering any factual or "
                "product-related question."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A focused natural-language search query derived "
                            "from the user's question."
                        ),
                    }
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_support_ticket",
            "description": (
                "Create a support ticket in the issue tracker. Use when the "
                "knowledge base lacks an answer, or when the user explicitly "
                "asks to open a ticket. All four fields must be collected "
                "from the user before calling; never invent a name or email."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "The user's full name.",
                    },
                    "email": {
                        "type": "string",
                        "description": "The user's email address.",
                    },
                    "summary": {
                        "type": "string",
                        "description": "Short title describing the issue.",
                    },
                    "description": {
                        "type": "string",
                        "description": (
                            "Detailed description of the problem, including "
                            "any context gathered during the conversation."
                        ),
                    },
                },
                "required": ["name", "email", "summary", "description"],
                "additionalProperties": False,
            },
        },
    },
]
