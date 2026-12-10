# Nexus Library client

The React client sends questions to Flask and displays streamed responses with links to the original files. A manager can choose who can search each upload, manage accounts and review query history.

## Local development

Start Flask using the [first-run instructions](../README.md#try-it-without-cloud-services). In this directory, run `npm ci` followed by `npm run dev`. Open the local URL printed by Vite. Requests under `/api` go through the development proxy to Flask on 127.0.0.1 port 5001. The browser uses the same origin for sign-in, search and file previews.

## Production build

Run `npm run lint` and `npm run build`. Flask serves the compiled files in `dist/` alongside its API. Keep the default API location unless you configure a same-origin reverse proxy with a custom path in `VITE_API_BASE`. Never put credentials in Vite variables.
