from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from prompt import user_goal_prompt
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Optional, Tuple, Any, Callable
from pipedream import Pipedream
import asyncio

cfg = RunnableConfig(recursion_limit=100)
PIPEDREAM_MCP_URL = "https://remote.mcp.pipedream.net/v3"

def initialize_model(google_api_key: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=google_api_key
    )

async def setup_agent_with_tools(
    google_api_key: str,
    pipedream_client_id: str,
    pipedream_client_secret: str,
    pipedream_project_id: str,
    pipedream_environment: str,
    pipedream_external_user_id: str,
    secondary_tool: str,
    progress_callback: Optional[Callable[[str], None]] = None
) -> Any:
    """
    Set up the agent with YouTube and either Google Drive or Notion via Pipedream.
    """
    try:
        if secondary_tool not in {"Drive", "Notion"}:
            raise ValueError("The secondary tool must be Drive or Notion.")

        if pipedream_environment not in {"development", "production"}:
            raise ValueError("Pipedream environment must be development or production.")

        if progress_callback:
            progress_callback("Setting up agent with tools... ✅")

        # Pipedream issues and refreshes the short-lived token used by MCP.
        pipedream = Pipedream(
            client_id=pipedream_client_id,
            client_secret=pipedream_client_secret,
            project_id=pipedream_project_id,
            project_environment=pipedream_environment,
        )
        access_token = pipedream.raw_access_token
        if not access_token:
            raise RuntimeError("Pipedream did not return an access token.")

        app_slugs = ["youtube_data_api"]
        if secondary_tool == "Drive":
            app_slugs.append("google_drive")
            integration_name = "Google Drive"
        else:
            app_slugs.append("notion")
            integration_name = "Notion"

        if progress_callback:
            progress_callback(f"Added {integration_name} integration... ✅")

        tools_config = {
            "pipedream": {
                "url": PIPEDREAM_MCP_URL,
                "transport": "streamable_http",
                "headers": {
                    "Authorization": f"Bearer {access_token}",
                    "x-pd-project-id": pipedream_project_id,
                    "x-pd-environment": pipedream_environment,
                    "x-pd-external-user-id": pipedream_external_user_id,
                    "x-pd-app-slug": ",".join(app_slugs),
                },
            }
        }

        if progress_callback:
            progress_callback("Initializing MCP client... ✅")
        # Initialize MCP client with configured tools
        mcp_client = MultiServerMCPClient(tools_config)
        
        if progress_callback:
            progress_callback("Getting available tools... ✅")
        # Get all tools
        tools = await mcp_client.get_tools()
        
        if progress_callback:
            progress_callback("Creating AI agent... ✅")
        # Create agent with initialized model
        mcp_orch_model = initialize_model(google_api_key)
        agent = create_react_agent(mcp_orch_model, tools)
        
        if progress_callback:
            progress_callback("Setup complete! Starting to generate learning path... ✅")
        
        return agent
    except Exception as e:
        print(f"Error in setup_agent_with_tools: {str(e)}")
        raise

def run_agent_sync(
    google_api_key: str,
    pipedream_client_id: str,
    pipedream_client_secret: str,
    pipedream_project_id: str,
    pipedream_environment: str,
    pipedream_external_user_id: str,
    secondary_tool: str,
    user_goal: str = "",
    progress_callback: Optional[Callable[[str], None]] = None
) -> dict:
    """
    Synchronous wrapper for running the agent.
    """
    async def _run():
        try:
            agent = await setup_agent_with_tools(
                google_api_key=google_api_key,
                pipedream_client_id=pipedream_client_id,
                pipedream_client_secret=pipedream_client_secret,
                pipedream_project_id=pipedream_project_id,
                pipedream_environment=pipedream_environment,
                pipedream_external_user_id=pipedream_external_user_id,
                secondary_tool=secondary_tool,
                progress_callback=progress_callback
            )
            
            # Combine user goal with prompt template
            learning_path_prompt = "User Goal: " + user_goal + "\n" + user_goal_prompt
            
            if progress_callback:
                progress_callback("Generating your learning path...")
            
            # Run the agent
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=learning_path_prompt)]},
                config=cfg
            )
            
            if progress_callback:
                progress_callback("Learning path generation complete!")
            
            return result
        except Exception as e:
            print(f"Error in _run: {str(e)}")
            raise

    # Run in new event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_run())
    finally:
        loop.close()
