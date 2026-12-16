# Deploy OMNI EXPERT MCP on Hugging Face Spaces

This repository can be deployed as a Docker Space. The MCP endpoint is `/mcp` and the public health check is `/health`.

## 1. Create a Docker Space

Create a new Space at https://huggingface.co/new-space, choose **Docker**, and select the free CPU hardware tier if available. Link this GitHub repository or push its contents to the Space repository.

## 2. Add secrets in Space Settings

Never commit secrets to GitHub. In **Settings → Variables and secrets**, add:

- `OMNI_HOST_API_KEY`: a long, random secret used as the Bearer token by MCP clients.
- At least one provider credential supported by this project, for example `OMNI_OPENAI_API_KEY`, `OMNI_ANTHROPIC_API_KEY`, or `OMNI_GEMINI_API_KEY`.
- Set the provider/model routing variables documented in the main README when needed.

## 3. Connect an MCP client

After the Space finishes building, use:

- MCP URL: `https://YOUR-SPACE-NAME.hf.space/mcp`
- Transport: Streamable HTTP
- Authorization header: `Bearer YOUR_OMNI_HOST_API_KEY`

The tool exposed is `omni_expert_chat`.

## 4. Verify

Open `https://YOUR-SPACE-NAME.hf.space/health`. It should return a JSON status response. Then connect an MCP client and call `omni_expert_chat`.

## Important

- Free Spaces may sleep when idle and can have resource limits; cold starts are expected.
- Provider API usage may still cost money. Hosting being free does not make model API calls free.
- Keep the existing Render service until the new Space passes both the health check and an authenticated MCP tool call.
- Do not put API keys in GitHub, screenshots, or chat messages.
