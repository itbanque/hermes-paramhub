# ParamHub for Hermes Agent

[ParamHub](https://paramhub.com) as a model provider in [Hermes Agent](https://hermes-agent.nousresearch.com). ParamHub is a pay-per-token API for Kimi and GLM models: prepaid credit, no subscription.

```sh
hermes plugins install paramhub --enable
```

Or straight from this repository: `hermes plugins install itbanque/hermes-paramhub --enable`.

The installer asks for your key and saves it in `~/.hermes/.env` as `PARAMHUB_API_KEY`. Create a key at [paramhub.com/dashboard/keys](https://paramhub.com/dashboard/keys).

Then pick the provider and a model:

```sh
hermes model
```

Or name them when you start Hermes:

```sh
hermes chat --provider paramhub -m kimi-k3.1-pro
```

## Models

| Model | Context | Thinking levels | Thinking off |
|---|---|---|---|
| `kimi-k3.1-pro` | 1,048,576 | low, high, max | yes |
| `GLM-5.3` | 1,048,576 | low, high, max | no, `low` is sent |
| `GLM-5.2` | 1,048,576 | high, max | yes |
| `candid` | 1,048,576 | none | |

`/reasoning` and `--reasoning` work on the models with thinking levels. A level a model does not have is sent as one it has: `medium` as `high` and `xhigh` as `max` on `kimi-k3.1-pro` and `GLM-5.3`; `xhigh` as `max` on `GLM-5.2`; any other one as the nearest weaker level, or the weakest the model has. With no level chosen, none is sent and the model uses its default.

`hermes model` reads the model list from ParamHub.

`hermes insights` shows an estimated cost from the per-token prices in this plugin. Current prices are on [paramhub.com/pricing](https://paramhub.com/pricing). Your ParamHub dashboard has the amounts actually charged.

## What it does

The plugin registers one provider, `paramhub`, that talks to `https://api.paramhub.com/v1` (OpenAI-compatible Chat Completions) in Hermes's default request shape. It adds no tools, hooks, commands or Python dependencies, starts no background process, updates nothing by itself and sends no telemetry.

## Where your data goes

- **Requests.** Hermes sends your prompts, the conversation history, tool definitions and tool results to `https://api.paramhub.com/v1`, with your key. The model picker calls `GET /v1/models` with the same key. If you set `PARAMHUB_BASE_URL`, both go to that address instead.
- **What ParamHub does with them.** ParamHub does not store the content of prompts or model outputs in its logs. To answer a request, the content is sent to a third-party inference provider that serves the chosen model; these providers are mostly in Asia, including China and Singapore. For each request it keeps the time, model, token counts, cost, key name and IP address, for up to 12 months. Details: [paramhub.com/legal/privacy](https://paramhub.com/legal/privacy).
- **Your key.** The plugin never reads a credential file. Hermes stores `PARAMHUB_API_KEY` and hands it to the provider like any other API-key provider.
- **Billing.** Requests are charged per token against your prepaid ParamHub balance. The plugin makes no payments.

## Remove

```sh
hermes plugins remove paramhub
```

Your key stays in `~/.hermes/.env` until you delete the `PARAMHUB_API_KEY` line.

## Other agents

`npx paramhub setup` configures Claude Code, Codex CLI, OpenCode, Kilo Code CLI, oh-my-pi, Cline CLI, Pi, Qwen Code, goose and Aider. Guides: [paramhub.com/guides](https://paramhub.com/guides).
