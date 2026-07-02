import json
import asyncio
from datetime import datetime
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

# Initialize MCP server
server = Server("savesmart-mcp")

CURRENT_DATE = datetime.now().strftime("%B %d, %Y")

# --- Simulated data store ---
# In production this would connect to real databases
USERS = {
    "justin": {
        "name": "Justin",
        "location": "San Diego, CA",
        "has_kids": True,
        "kids_ages": [8, 10],
        "monthly_savings_goal": 500,
        "connected_bank": True
    }
}

SPENDING_PATTERNS = {
    "justin": [
        {"merchant": "Vons", "category": "Groceries", "frequency": "weekly", "avg_amount": 120.00, "confidence": 0.85},
        {"merchant": "Shell", "category": "Gas", "frequency": "biweekly", "avg_amount": 65.00, "confidence": 0.78},
        {"merchant": "Starbucks", "category": "Coffee", "frequency": "weekly", "avg_amount": 9.50, "confidence": 0.92},
        {"merchant": "Amazon", "category": "Shopping", "frequency": "monthly", "avg_amount": 87.00, "confidence": 0.71}
    ]
}

SAVINGS_OPPORTUNITIES = {
    "Groceries": [
        "Ralphs Buy 5 Save $5 event running this week",
        "Vons digital coupons available in app — load before shopping",
        "Costco bulk buying saves 20-30% on staples"
    ],
    "Gas": [
        "Costco Fenton Parkway typically $0.30-0.50 below average",
        "Fill up Monday or Tuesday — prices rise Thursday-Sunday",
        "GasBuddy app shows real-time prices near you"
    ],
    "Coffee": [
        "Brewing at home saves $8-12/week vs daily Starbucks",
        "Starbucks app has free drink rewards — check your points",
        "Costco whole bean coffee is 40% cheaper per cup"
    ],
    "Shopping": [
        "Amazon price tracking via CamelCamelCamel before buying",
        "Wait for Prime Day in July for electronics",
        "Facebook Marketplace for kids items they outgrow quickly"
    ]
}


# --- TOOL 1: Get user profile ---
@server.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="get_user_profile",
            description="Get a user's profile including location, family situation, and savings goal",
            inputSchema={
                "type": "object",
                "properties": {
                    "user_id": {
                        "type": "string",
                        "description": "The user's ID"
                    }
                },
                "required": ["user_id"]
            }
        ),
        types.Tool(
            name="get_spending_patterns",
            description="Get detected spending patterns for a user based on their transaction history",
            inputSchema={
                "type": "object",
                "properties": {
                    "user_id": {
                        "type": "string",
                        "description": "The user's ID"
                    }
                },
                "required": ["user_id"]
            }
        ),
        types.Tool(
            name="get_savings_opportunities",
            description="Get current savings opportunities for a specific spending category",
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Spending category: Groceries, Gas, Coffee, or Shopping"
                    }
                },
                "required": ["category"]
            }
        ),
        types.Tool(
            name="get_weekly_briefing",
            description="Generate a personalized weekly savings briefing for a user",
            inputSchema={
                "type": "object",
                "properties": {
                    "user_id": {
                        "type": "string",
                        "description": "The user's ID"
                    }
                },
                "required": ["user_id"]
            }
        ),
        types.Tool(
            name="log_savings",
            description="Log a savings action the user has taken",
            inputSchema={
                "type": "object",
                "properties": {
                    "user_id": {"type": "string"},
                    "category": {"type": "string"},
                    "amount_saved": {"type": "number"},
                    "description": {"type": "string"}
                },
                "required": ["user_id", "category", "amount_saved"]
            }
        )
    ]


# --- TOOL EXECUTION ---
@server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_user_profile":
        user_id = arguments["user_id"].lower()
        user = USERS.get(user_id)
        if user:
            return [types.TextContent(
                type="text",
                text=json.dumps(user, indent=2)
            )]
        return [types.TextContent(type="text", text=f"User {user_id} not found")]

    elif name == "get_spending_patterns":
        user_id = arguments["user_id"].lower()
        patterns = SPENDING_PATTERNS.get(user_id, [])
        return [types.TextContent(
            type="text",
            text=json.dumps(patterns, indent=2)
        )]

    elif name == "get_savings_opportunities":
        category = arguments["category"]
        opportunities = SAVINGS_OPPORTUNITIES.get(category, [])
        return [types.TextContent(
            type="text",
            text=json.dumps({
                "category": category,
                "opportunities": opportunities,
                "date": CURRENT_DATE
            }, indent=2)
        )]

    elif name == "get_weekly_briefing":
        user_id = arguments["user_id"].lower()
        user = USERS.get(user_id, {})
        patterns = SPENDING_PATTERNS.get(user_id, [])

        briefing = {
            "user": user.get("name", "Unknown"),
            "date": CURRENT_DATE,
            "upcoming_spending": [
                {
                    "merchant": p["merchant"],
                    "expected_amount": p["avg_amount"],
                    "confidence": p["confidence"]
                }
                for p in patterns if p["confidence"] > 0.7
            ],
            "top_opportunities": [
                "Load Vons digital coupons before your weekly grocery run",
                "Fill up at Costco Fenton Parkway this week — prices rising Friday",
                "Check Starbucks app for reward points before next visit"
            ],
            "estimated_weekly_savings": 45.00
        }

        return [types.TextContent(
            type="text",
            text=json.dumps(briefing, indent=2)
        )]

    elif name == "log_savings":
        entry = {
            "user_id": arguments["user_id"],
            "category": arguments["category"],
            "amount_saved": arguments["amount_saved"],
            "description": arguments.get("description", ""),
            "timestamp": datetime.now().isoformat()
        }

        # Append to savings log file
        try:
            with open("savings_log.json", "r") as f:
                log = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            log = []

        log.append(entry)

        with open("savings_log.json", "w") as f:
            json.dump(log, f, indent=2)

        return [types.TextContent(
            type="text",
            text=f"Logged ${arguments['amount_saved']:.2f} saved on {arguments['category']}"
        )]

    return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


# --- Run server ---
async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())