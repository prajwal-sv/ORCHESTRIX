# ORCHESTRIX

ORCHESTRIX is a VS Code sidebar for sending software-development requests to the local ORCHESTRIX backend and viewing agent results.

## Requirements

- Visual Studio Code 1.150 or newer
- The ORCHESTRIX FastAPI backend running locally
- Ollama running with the model configured by the backend

The backend URL defaults to `http://127.0.0.1:8000`. Configure it with **ORCHESTRIX: Open Settings** or the `orchestrix.backendUrl` setting. The request timeout can be changed with `orchestrix.requestTimeoutMs`.

## Development

From this directory:

```sh
npm install
npm run compile
npm run lint
npm test
```

To create a production build, run `npm run build`. To create an installable VSIX, set the extension publisher in `package.json`, then run `npm run package`.

## Features

- Submit requests through the Activity Bar sidebar.
- View backend connectivity and registered agents.
- Inspect available agent details and the latest task result.
- Cancel active requests and inspect completed task status.
- Review proposed file changes through the backend API.

File changes remain controlled by the backend; the extension does not directly apply proposed changes.
