# Connect OMNI EXPERT to ChatGPT

This connection uses a ChatGPT GPT Action. It lets a configured ChatGPT GPT send a user's task to your OMNI EXPERT API and receive its answer. It does **not** replace ChatGPT's underlying model or automatically connect this repository to every ChatGPT conversation.

## 1. Deploy the API securely

1. Deploy this repository on a server you control.
2. Set the provider credentials for the models you actually use.
3. Set `OMNI_HOST_API_KEY` to a long, random secret. Keep it private.
4. Serve the API over HTTPS. Do not expose an unauthenticated development server.
5. Check `GET /health` and confirm it returns status `ok`.

For a local smoke test, run:

```bash
uvicorn omni_expert.api:app --app-dir src --host 127.0.0.1 --port 8000
```

A local address such as `127.0.0.1` is not reachable by ChatGPT's hosted Action service; deployment with a public HTTPS URL is required.

## 2. Create the ChatGPT Action

1. Open the GPT builder in ChatGPT and create or edit a GPT.
2. Add an Action and import `docs/chatgpt-action-openapi.yaml`.
3. Replace `https://YOUR-OMNI-EXPERT-DOMAIN` in the schema with your real HTTPS API origin.
4. Configure Authentication as **API Key**, choose **Bearer**, and enter the same value as `OMNI_HOST_API_KEY`.
5. Save and test the action with a harmless question.

## 3. What the action can do

- Send a task to OMNI EXPERT using `POST /v1/chat`.
- Route the task to a specialist and configured model provider.
- Continue a conversation by reusing `conversation_id`.
- Return the answer and routing metadata to ChatGPT.

## Security and limitations

- Never commit provider keys or `OMNI_HOST_API_KEY` to GitHub.
- Use HTTPS, strong secrets, rate limiting, monitoring, and access controls before production use.
- The action sends the task text to your OMNI EXPERT server and configured AI providers.
- This is a user-configured GPT Action. It does not make OMNI EXPERT callable from this ordinary ChatGPT conversation until the action is configured and made available in the ChatGPT interface.
- External actions such as publishing, purchasing, deleting, or modifying customer systems still need explicit approval and purpose-built integrations.
