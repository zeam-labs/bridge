# ZEAM :: Bridge

Let agents into your service. Charge per call, admit listed keys, or both, over MCP and HTTP on Base. x402 clients pay for every tool, and MPP clients for a tool priced per call whose fee covers the gas of its transfer.
No sign-up and no API key for the agent.

- `node/`: `@zeambridge/bridge` on npm (Node 18+)
- `python/`: `zeambridge` on PyPI (Python 3.9+)
- `wordpress/`: the WordPress plugin; its `lib/src/` is the reference engine
- `docs/SELL.md`: selling with ZEAM :: Bridge
- `docs/AGENTS.md`: paying a ZEAM :: Bridge seller as an agent: with a pass, with the Pass client, or with any x402 or MPP client
- `docs/ENGINE.md`: the engine and its constants

Formerly ZEAM :: Pass: `@zeam-labs/pass` and `zeam-pass` keep working and point here. ZEAM :: Pass is now the buyer side: https://zeampass.com/

The seller keeps 98% of every sale; 2% goes to ZEAM. A gate's first 10,000 checks a month are free.

No onboarding: no account, no API key, no approval. ZEAM's relay sends the signed transactions and can't redirect them.
The one thing a seller brings is a wallet address on Base that it controls. Base mainnet is the only network: there
is no testnet.

## Install and a minimal example

ZEAM :: Bridge is a plugin for Node.js, Python and WordPress: a paywall, a gate or both in front of your API or MCP server.
Each example below serves one paid tool at `/agents/mcp` (MCP) and `POST /agents/v1/<tool>` (HTTP). A call with no
payment answers 402 with the price.

Replace `0xYourWalletAddress` before you run one: `payout` is a wallet address on Base that you control, and your
earnings are paid to it. The plugin refuses a placeholder.

### Node, with Express

    npm install @zeambridge/bridge express

```js
import express from 'express'
import { bridge } from '@zeambridge/bridge'

const agents = bridge({
  name: 'acme',
  mode: 'paywall',
  price: '0.10',
  payout: '0xYourWalletAddress',
})
agents.tool({
  name: 'add',
  description: 'Adds two numbers.',
  inputSchema: {
    type: 'object',
    properties: { a: { type: 'number' }, b: { type: 'number' } },
    required: ['a', 'b'],
  },
  run: async ({ a, b }) => ({ sum: a + b }),
})

const app = express()
app.use(agents.express('/agents'))
app.listen(3000)
```

Save it as `app.mjs` and run `node app.mjs`. Check it: an unpaid call answers 402 with the price.

    curl -i -X POST http://127.0.0.1:3000/agents/v1/add -H 'content-type: application/json' -d '{"a":2,"b":3}'

Options, prices per tool, the gate and fetch hosts: [node/README.md](node/README.md)

### Python, with FastAPI

    pip install zeambridge fastapi uvicorn

```python
from fastapi import FastAPI
from zeam_bridge import Bridge

agents = Bridge(name="acme", payout="0xYourWalletAddress", price="0.10")

@agents.tool(description="Multiplies two numbers.", input_schema={"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]})
def multiply(a, b):
    return {"product": a * b}

app = FastAPI()
app.mount("/agents", agents.asgi())
```

Save it as `app.py` and run `uvicorn app:app --port 3000`. Check it: an unpaid call answers 402 with the price.

    curl -i -X POST http://127.0.0.1:3000/agents/v1/multiply -H 'content-type: application/json' -d '{"a":2,"b":3}'

Flask, Django and the options: [python/README.md](python/README.md)

### WordPress

No code. Download the plugin zip from https://zeambridge.com/install#wordpress-h and use Plugins → Add New →
Upload Plugin. The plugin is ZEAM Bridge; its folder and routes keep the name it had before 2.0.0, so the folder is
`zeam-pass` and agents call `/wp-json/zeam-pass/`; the download is `https://zeambridge.com/downloads/zeam-bridge.zip`. Before you activate, add `define('ZEAM_BRIDGE_KEY', '…');` (32 or more random characters) to
`wp-config.php` and keep it. Activate, connect your payout wallet on the plugin's settings page, and choose gate,
paywall or both. Agents get two tools over your posts, `search_posts` (argument `q`) and `read_post` (argument
`id`). Check it, your site's address in place of your.site, with `POST https://your.site/wp-json/zeam-pass/v1/search_posts` and the body `{"q":"hello"}`: an
unpaid call answers 402. The steps in full:
[wordpress/zeam-pass/readme.txt](wordpress/zeam-pass/readme.txt)

Site: https://zeambridge.com · Docs: https://zeambridge.com/install · Agents: https://zeampass.com/agents

This repository is the published source of each release. Issues are welcome; changes are made upstream.

License: Apache-2.0, except the WordPress plugin in `wordpress/zeam-pass/`, which is GPL-2.0-only. Patent pending. Contact: info@zeamlabs.com
