# Learning Path Generator with Model Context Protocol (MCP)

This project is a Streamlit-based web application that generates personalized learning paths using the Model Context Protocol (MCP). It integrates with various services including YouTube, Google Drive, and Notion to create comprehensive learning experiences.

## Features

- 🎯 Generate personalized learning paths based on your goals
- 🎥 Integration with YouTube for video content
- 📁 Google Drive integration for document storage
- 📝 Notion integration for note-taking and organization
- 🚀 Real-time progress tracking
- 🎨 User-friendly Streamlit interface

## Prerequisites

- Python 3.10+
- Google AI Studio API key
- Pipedream account with a Connect project and API client



## Pipedream setup

The old per-service Pipedream URLs are no longer used. This app now connects to
Pipedream's developer MCP endpoint (`https://remote.mcp.pipedream.net/v3`) and
selects YouTube Data plus Drive or Notion using app-slug headers.

1. Create or select a project in [Pipedream Connect](https://connect.pipedream.com).
2. Open **Settings → API** and create a **Client secret** API client for that
   project. Copy its client ID and secret; the secret is shown only once.
3. Copy the project ID (`proj_...`) and choose the matching environment:
   `development` or `production`.
4. In the app sidebar, enter the client ID, secret, project ID, environment,
   and a stable, unique external user ID (for example, your email address).
5. On the first use of YouTube Data, Drive, or Notion, authorize the requested
   Pipedream connection when prompted.

The app uses these Pipedream app slugs: `youtube_data_api`, `google_drive`, and
`notion`. The server URL is fixed by the app; do not paste an app catalog page
URL or the old per-service endpoint into the app.

**Security:** keep your client secret private. If deploying this app for other
people, use a private deployment or add user authentication and assign each
authenticated user a unique external user ID; never share one user's external
ID across users. For production deployments, store the Pipedream credentials
in the hosting platform's secret manager instead of asking end users to enter
them.

## Running the Application

To start the application, run:
```bash
streamlit run app.py
```

The application will be available at `http://localhost:8501` by default.

## deploy URL:https://learning-path-generator-in-yt-drive.streamlit.app/

## Usage

1. Enter your Google AI Studio API key and Pipedream Connect credentials in the sidebar
2. Select your preferred secondary tool (Drive or Notion)
3. Enter your learning goal (e.g., "I want to learn python basics in 3 days")
4. Click "Generate Learning Path" to create your personalized learning plan

If Pipedream returns an account-connection link, open it and authorize that app
for the same external user ID before retrying.

## Project Structure

- `app.py` - Main Streamlit application
- `utils.py` - Utility functions and helper methods
- `prompt.py` - Prompt template
- `requirements.txt` - Project dependencies
