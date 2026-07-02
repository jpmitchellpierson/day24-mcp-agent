import streamlit as st
from agent import run_agent

st.set_page_config(
    page_title="SaveSmart MCP Agent",
    page_icon="🔌",
    layout="wide"
)

st.title("🔌 SaveSmart MCP Agent")
st.caption("Claude connects to SaveSmart tools via Model Context Protocol — the new standard for AI tool integration.")

st.divider()

# --- Sidebar ---
with st.sidebar:
    st.header("🔧 MCP Server Tools")
    st.write("The agent has access to these tools via MCP:")

    tools = [
        ("get_user_profile", "Fetches user profile and preferences"),
        ("get_spending_patterns", "Retrieves detected spending patterns"),
        ("get_savings_opportunities", "Gets current savings deals by category"),
        ("get_weekly_briefing", "Generates personalized weekly briefing"),
        ("log_savings", "Records savings actions taken")
    ]

    for tool_name, description in tools:
        with st.expander(f"🔧 {tool_name}"):
            st.caption(description)

    st.divider()
    st.info("MCP lets Claude discover and use tools from any compatible server — no custom integration code needed.")

# --- Main ---
st.subheader("Ask SaveSmart anything")

sample_requests = [
    "Give me my weekly savings briefing",
    "What are my biggest spending patterns?",
    "How can I save on groceries this week?",
    "Log that I saved $12 on groceries by using digital coupons",
    "What savings opportunities do I have for gas?"
]

st.write("**Try these:**")
cols = st.columns(len(sample_requests))
for i, request in enumerate(sample_requests):
    with cols[i]:
        if st.button(request, use_container_width=True, key=f"sample_{i}"):
            st.session_state.selected_request = request

# Text input
user_input = st.text_input(
    "Or type your own request:",
    value=st.session_state.get("selected_request", ""),
    placeholder="e.g. What should I know about my spending this week?"
)

if st.button("🚀 Ask SaveSmart", type="primary"):
    if user_input:
        with st.spinner("Connecting to MCP server and processing request..."):
            try:
                response = run_agent(user_input)

                st.divider()
                st.subheader("💬 SaveSmart Response")
                with st.container(border=True):
                    st.write(response)

            except Exception as e:
                st.error(f"Error: {str(e)}")
                st.caption("Make sure server.py is in the same directory.")
    else:
        st.warning("Please enter a request.")