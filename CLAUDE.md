# CLAUDE.md

> Stacks on the workspace root `CLAUDE.md`, which loads by itself. Only what the code does not show.

MCP server for AWS Bedrock (text, image, video and embeddings). Public (MIT), published to npm as `bedrock-multi-model-mcp` and to the MCP Registry, and used locally as the `bedrock` MCP server.

## Run and check

```
npm install
npm run lint     # tsc --noEmit
npm test         # builds, then node --test on dist/
```

- npm, not pnpm: the lockfile, scripts and `prepublishOnly` flow assume it.
- Tests run the compiled `dist/`, and `tsc` never deletes outputs. After removing a source file run `npm run clean`, or its stale `*.test.js` keeps running.
- A running server reads `dist/data/`, not `src/data/`: run `npm run build` after editing a registry JSON.
- Billed: `npm run benchmark`, `bedrock_doctor` and every live tool call. `benchmark` also rewrites the README block between `<!-- benchmark:start -->` and `<!-- benchmark:end -->`; do not edit that block by hand. `node scripts/benchmark.mjs --from docs/benchmark/results.json` only re-renders the table.
- `python scripts/build_pictures.py` draws the README pictures in `docs/readme/` from `src/` and `docs/benchmark/results.json`; never edit those SVGs. Run it after a change to a tool, the text registry or a README count: it stops when one no longer fits.
- Free, no credentials: `npm run lifecycle` (every registry id against AWS's Legacy and end-of-life page) and `npm run new-models` (model cards neither in the catalog nor in `scripts/model-skips.json`; exit 2 when too many pages failed to fetch).

## Not visible in the code

- A `v*` tag runs `release.yml`: npm trusted publishing, then the MCP Registry, then the `.mcpb` bundle on the GitHub release. npm's trusted publisher is bound to the file name `release.yml` and the environment `release`, so renaming either breaks publishing.
- The version sits in `package.json` and twice in `server.json` (a test fails on skew). `mcpb/manifest.json` carries `0.0.0` on purpose: the pack script stamps it.
- `lifecycle.yml` runs weekly and on PRs that touch `src/data/`. Its second job opens or updates one issue, "New Bedrock model cards not in the catalog".
- Legacy models are removed, because AWS blocks new customers from them. The exception is the 16 Stability entries in `scripts/lifecycle-allow.json`, kept until their end of life on 2027-05-09 (checked 2026-12-29); from that day the check fails and they come out.
- `price` in `src/data/text-models.json` is USD per 1M tokens from the AWS Price List bulk files (us-east-1, on-demand standard, read 2026-11-20); `us.` ids use the non-global price. Every cost shown is an estimate.

## Gotchas

- Auth belongs to the SDK: it uses bearer auth whenever `AWS_BEARER_TOKEN_BEDROCK` exists, even empty, which then fails every call with "the `token` is not defined", so `client.ts` deletes an empty value. On Windows an empty or missing key is first read from the user environment, because the Claude desktop app does not pass it to the servers it starts. Never log the value.
- Do not add retries around `StartAsyncInvoke` (a retry bills a second video), and keep the abort signal off `startVideoGeneration`: a start cancelled after it was sent can leave a billed job with no ARN.
- Text runs in `AWS_REGION` (us-east-1). Stability and Luma models and the video output bucket are in us-west-2.
- Many models need the `us.` inference profile for on-demand calls; the registries store the form that was verified to work.
- The `structured_output`, `effort` and `noTemperature` flags are measured per model. A model can accept `textFormat` and ignore it, so check that the reply matches the schema before flagging it. GPT-OSS prefixes its JSON with a stray `B` (`parseJsonReply` handles it).
- bedrock-mantle (Gemma 4) is Chat Completions under `/openai/v1`, not `/v1`; only the bearer token is wired; `reasoning_effort` stops at `xhigh`; a reasoning model can spend a small `max_tokens` on thinking and return empty content with `finish_reason: length`. Claude models stay on Converse.
- Stability edit services exist only on the `us.stability.*` profile. The three upscalers default to webp because their 4x PNG exceeds the 16 MB response limit, and Fast and Creative Upscale take at most 1,048,576 input pixels.
- Cohere Embed v4 returns `embeddings` keyed by type (`{ float: [...] }`), v3 a bare array.
- A model card can be missing from AWS's index page and listed only on its provider page, so the new-model watcher reads both.

## Rules here

The `files` option and image inputs send local content to a model provider. Keep these, from a security review:

- When `BEDROCK_MCP_FILES_ROOT` is unset and the working folder is a home folder or a drive root, `files` stays off (a desktop client can start the server there).
- The root check runs on the path as written before any file call, and again on the real path.
- `isNetworkPath` refuses UNC and device paths before the file is touched, in `loadFiles` and `readImageFile`: opening one on Windows offers the user's NTLM credentials to that host.
- A refused file fails the whole call before any billed request.
