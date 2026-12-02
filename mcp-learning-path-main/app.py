import re
from typing import Any
from urllib.parse import parse_qs, urlparse

import streamlit as st
from utils import run_agent_sync

st.set_page_config(page_title="MCP POC", page_icon="🤖", layout="wide")

st.title("Model Context Protocol(MCP) - Learning Path Generator")

CONNECT_URL_PATTERN = re.compile(
    r"https://pipedream\.com/_static/connect\.html\?[^\s\]\)<>\"']+"
)
CONNECT_APP_LABELS = {
    "youtube_data_api": "YouTube Data",
    "google_drive": "Google Drive",
    "notion": "Notion",
}


def message_content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            item if isinstance(item, str) else item.get("text", "")
            for item in content
            if isinstance(item, str)
            or (isinstance(item, dict) and isinstance(item.get("text"), str))
        )
    return ""


def get_pipedream_connect_links(messages: list[Any]) -> dict[str, str]:
    connect_links = {}
    for message in messages:
        if getattr(message, "type", None) != "tool":
            continue

        text = message_content_to_text(message.content)
        for match in CONNECT_URL_PATTERN.finditer(text):
            url = match.group(0).rstrip(".,;:")
            parsed_url = urlparse(url)
            query = parse_qs(parsed_url.query)
            app_slug = query.get("app", [""])[0]
            if (
                parsed_url.netloc == "pipedream.com"
                and parsed_url.path == "/_static/connect.html"
                and query.get("token")
                and query.get("connectLink") == ["true"]
                and app_slug
            ):
                connect_links[app_slug] = url
    return connect_links


# Initialize session state for progress
if 'current_step' not in st.session_state:
    st.session_state.current_step = ""
if 'progress' not in st.session_state:
    st.session_state.progress = 0
if 'last_section' not in st.session_state:
    st.session_state.last_section = ""
if 'is_generating' not in st.session_state:
    st.session_state.is_generating = False

# Sidebar for API and URL configuration
st.sidebar.header("Configuration")

# API Key input
google_api_key = st.sidebar.text_input("Google API Key", type="password")

# Pipedream Connect configuration
st.sidebar.subheader("Pipedream Connect")
pipedream_client_id = st.sidebar.text_input("Pipedream Client ID").strip()
pipedream_client_secret = st.sidebar.text_input(
    "Pipedream Client Secret",
    type="password",
).strip()
pipedream_project_id = st.sidebar.text_input(
    "Pipedream Project ID",
    placeholder="proj_...",
).strip()
pipedream_environment = st.sidebar.selectbox(
    "Pipedream Environment",
    ["development", "production"],
)
pipedream_external_user_id = st.sidebar.text_input(
    "Pipedream External User ID",
    help="Use a stable, unique ID for your account, such as your email address.",
).strip()

# Secondary tool selection
secondary_tool = st.sidebar.radio(
    "Select Secondary Tool:",
    ["Drive", "Notion"]
)

# Quick guide before goal input
st.info("""
**Quick Guide:**
1. Enter your Google API key and Pipedream Connect credentials
2. Select Drive or Notion; YouTube Data is connected automatically
3. Enter a clear learning goal, for example:
    - "I want to learn python basics in 3 days"
    - "I want to learn data science basics in 10 days"
""")

# Main content area
st.header("Enter Your Goal")
user_goal = st.text_input("Enter your learning goal:",
                        help="Describe what you want to learn, and we'll generate a structured path using YouTube content and your selected tool.")

# Progress area
progress_container = st.container()
progress_bar = st.empty()

def update_progress(message: str):
    """Update progress in the Streamlit UI"""
    st.session_state.current_step = message
    
    # Determine section and update progress
    if "Setting up agent with tools" in message:
        section = "Setup"
        st.session_state.progress = 0.1
    elif "Added Google Drive integration" in message or "Added Notion integration" in message:
        section = "Integration"
        st.session_state.progress = 0.2
    elif "Creating AI agent" in message:
        section = "Setup"
        st.session_state.progress = 0.3
    elif "Generating your learning path" in message:
        section = "Generation"
        st.session_state.progress = 0.5
    elif "Learning path generation complete" in message:
        section = "Complete"
        st.session_state.progress = 1.0
        st.session_state.is_generating = False
    else:
        section = st.session_state.last_section or "Progress"
    
    st.session_state.last_section = section
    
    # Show progress bar
    progress_bar.progress(st.session_state.progress)
    
    # Update progress container with current status
    with progress_container:
        # Show section header if it changed
        if section != st.session_state.last_section and section != "Complete":
            st.write(f"**{section}**")
        
        # Show message with tick for completed steps
        if message == "Learning path generation complete!":
            st.success("All steps completed! 🎉")
        else:
            prefix = "✓" if st.session_state.progress >= 0.5 else "→"
            st.write(f"{prefix} {message}")

# Generate Learning Path button
if st.button("Generate Learning Path", type="primary", disabled=st.session_state.is_generating):
    if not google_api_key:
        st.error("Please enter your Google API key in the sidebar.")
    elif not all((
        pipedream_client_id,
        pipedream_client_secret,
        pipedream_project_id,
        pipedream_external_user_id,
    )):
        st.error("Please enter all Pipedream Connect credentials in the sidebar.")
    elif not user_goal:
        st.warning("Please enter your learning goal.")
    else:
        try:
            # Set generating flag
            st.session_state.is_generating = True
            
            # Reset progress
            st.session_state.current_step = ""
            st.session_state.progress = 0
            st.session_state.last_section = ""
            
            result = run_agent_sync(
                google_api_key=google_api_key,
                pipedream_client_id=pipedream_client_id,
                pipedream_client_secret=pipedream_client_secret,
                pipedream_project_id=pipedream_project_id,
                pipedream_environment=pipedream_environment,
                pipedream_external_user_id=pipedream_external_user_id,
                secondary_tool=secondary_tool,
                user_goal=user_goal,
                progress_callback=update_progress
            )
            
            # Display only the final response, or exact Pipedream links when
            # an account connection is required.
            st.header("Your Learning Path")
            messages = result.get("messages", []) if result else []
            connect_links = get_pipedream_connect_links(messages)
            if connect_links:
                st.info("Connect the requested Pipedream account(s), then generate the learning path again.")
                for app_slug, url in connect_links.items():
                    label = CONNECT_APP_LABELS.get(app_slug, app_slug.replace("_", " ").title())
                    st.link_button(f"Connect {label}", url)
            elif messages:
                final_response = next(
                    (
                        message
                        for message in reversed(messages)
                        if getattr(message, "type", None) == "ai"
                        and message_content_to_text(message.content).strip()
                    ),
                    None,
                )
                if final_response:
                    st.markdown(message_content_to_text(final_response.content))
                else:
                    st.error("The agent finished without a text response. Please try again.")
            else:
                st.error("No results were generated. Please try again.")
                st.session_state.is_generating = False
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")
            st.error("Please check your API keys and URLs, and try again.")
            st.session_state.is_generating = False
