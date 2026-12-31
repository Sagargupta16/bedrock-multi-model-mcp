# bedrock-multi-model-mcp

[![Stars](https://img.shields.io/github/stars/Sagargupta16/bedrock-multi-model-mcp?style=flat-square)](https://github.com/Sagargupta16/bedrock-multi-model-mcp/stargazers)
[![Forks](https://img.shields.io/github/forks/Sagargupta16/bedrock-multi-model-mcp?style=flat-square)](https://github.com/Sagargupta16/bedrock-multi-model-mcp/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/Sagargupta16/bedrock-multi-model-mcp?style=flat-square)](https://github.com/Sagargupta16/bedrock-multi-model-mcp/commits/main)
[![CI](https://img.shields.io/github/actions/workflow/status/Sagargupta16/bedrock-multi-model-mcp/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/Sagargupta16/bedrock-multi-model-mcp/actions/workflows/ci.yml)

An MCP server that lets your agent use the other models on Amazon Bedrock: Claude, GPT, Grok,
Kimi, Gemma, Mistral, Nova, Qwen, DeepSeek and more. It asks one, compares several, has a judge
score their answers blind or lets them discuss, and it makes images and video. Everything runs
on your own AWS account.

<p>
<picture>
  <source media="(max-width: 1011px) and (prefers-color-scheme: dark)" srcset="docs/readme/install-dark-phone.svg">
  <source media="(max-width: 1011px)" srcset="docs/readme/install-light-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/install-dark.svg">
  <img src="docs/readme/install-light.svg" width="880" alt="In a terminal, claude mcp add --scope user bedrock -- npx -y bedrock-multi-model-mcp adds the server, and claude mcp list shows it as Connected. The agent now has 11 tools, among them bedrock_ask, bedrock_compare, bedrock_judge and bedrock_panel. Someone types: ask qwen and nova for is_palindrome(s). bedrock_compare is called and returns both answers. Qwen3 Coder Next: 32 tokens in, 36 out, less than $0.0001, 1.0 s. Nova Pro: 28 in, 53 out, about $0.0002, 1.3 s. Estimated cost: about $0.0003 in total.">
</picture>
</p>

```bash
claude mcp add --scope user bedrock -- npx -y bedrock-multi-model-mcp
```

The server uses the AWS sign-in of your shell: a Bedrock API key in `AWS_BEARER_TOKEN_BEDROCK`, or
a profile, SSO or role. Start a new session and ask for another model by name. AWS bills every
model call to your account.

**[How it works](#how-it-works) | [Tools](#tools) | [Models](#supported-models) | [Install for your client](#install) | [Sign in to AWS](#sign-in-to-aws) | [Examples](#usage-examples) | [Benchmark](#benchmark) | [Troubleshooting](#troubleshooting)**

## How It Works

<p>
<picture>
  <source media="(max-width: 1011px) and (prefers-color-scheme: dark)" srcset="docs/readme/how-it-works-dark-phone.svg">
  <source media="(max-width: 1011px)" srcset="docs/readme/how-it-works-light-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/how-it-works-dark.svg">
  <img src="docs/readme/how-it-works-light.svg" width="880" alt="One bedrock_compare call names four models: claude-opus, kimi-k3.1, nova-pro and gemma, with temperature 0.2 and effort high. Each name becomes its Bedrock model id, for example us.anthropic.claude-opus-5-6. Each model gets only the settings it takes: Claude Opus no temperature, Kimi K3.1 neither setting, Nova Pro no effort, and Gemma both, with effort sent as reasoning_effort. One Bedrock API key covers all four requests: three go to Converse on bedrock-runtime, Gemma goes to Chat Completions on bedrock-mantle. Three answers come back, and Kimi K3.1 reports Error: Too many tokens without stopping the others. Then your agent decides, because bedrock_compare shows who wrote what, or a judge model decides, because bedrock_judge hands it Answer A, B and C, shuffled and without names, for 1 to 10 points each.">
</picture>
</p>

1. **One call, short names.** The [catalog](src/data/) turns `claude-opus` or `gemma` into the model
   id that Bedrock wants, with the `us.` prefix where a model needs it. A full model id works too.
2. **Each model gets the request it accepts.** The server leaves `temperature` out for a model that
   refuses it, and in a comparison `effort` as well. What cannot be left out, such as a `schema` for
   Nova Pro, is refused for that model before AWS bills it.
3. **One key for all of them.** Every text model goes through the Converse API, except Gemma 4, which
   Bedrock serves only on its `bedrock-mantle` endpoint. With a profile or role instead of a key,
   everything but Gemma 4 works.
4. **The answers come back side by side**, each with tokens, time and, where the model has a list price, an estimated cost. A model that fails
   reports its own error and the rest still answer; Kimi K3.1 was rate-limited like this on
   2026-12-22. Then your agent decides, or a judge model that does not see who wrote what.

**Why:** Bedrock already gives one AWS account access to models from eleven text providers,
but each one is a different model ID, inference profile, region and request shape. This
server puts them behind eleven MCP tools and one set of AWS credentials, so an agent can
ask a second model for a review, run the same prompt across five models side by side, have
a judge model score those answers blind, or generate and edit an image, without leaving
the chat or writing SDK code.

Here is a judge at work:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/demo/judge-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/demo/judge-light.svg">
  <img alt="Terminal recording of bedrock_judge: Llama 4 Maverick, Nova Pro and DeepSeek V3.2 answer when to pick SQS over SNS, and Claude Opus 5 judges them blind. Llama 4 Maverick wins 9/10, DeepSeek V3.2 scores 8/10, Nova Pro 7/10." src="docs/demo/judge-dark.svg" width="800">
</picture>

A real `bedrock_judge` run from 2026-10-18, called through
[`scripts/call-tool.mjs`](scripts/call-tool.mjs) with the arguments in
[docs/demo/judge-args.json](docs/demo/judge-args.json). The output lines are excerpted from
that run with the table columns aligned; the full reply also carries the judge's reasoning
and all three answers. Llama 4 Maverick has since gone Legacy on Bedrock and left the
registry, so swap `llama4` for another model to rerun it.

## Tools

| Tool | Description |
|------|-------------|
| `bedrock_ask` | Send a prompt to any text model. Returns response with token counts, an estimated cost and latency. `schema` returns JSON that matches a JSON schema; `effort` sets the thinking depth; `files` adds local text files to the prompt; `level` picks a model instead of `model`; `conversation_id` keeps a follow-up conversation. |
| `bedrock_compare` | Same prompt to 2-5 models side by side. Compare quality, speed, and style. Takes `schema`, `effort`, `files` and `level` too. |
| `bedrock_judge` | Same prompt to 2-5 models, then a judge model scores the answers blind and picks a winner, optionally merging them into one answer. The verdict comes back as schema-checked JSON when the judge supports it. Takes `files` and `level`. |
| `bedrock_panel` | A short discussion between 2-5 models: they answer in turn, each seeing what the earlier ones said, with optional roles (critic, builder, fact-checker and more), 1-3 rounds and a closing summary from a moderator model. Returns the transcript. Takes `files` and `level`. |
| `bedrock_list_models` | List available text models with aliases, use cases, capabilities and the estimated price per 1M tokens. |
| `bedrock_doctor` | Check which text models work on your AWS account right now: one small billed call per model, one status each (`ok`, `throttled`, `denied`, `invalid` or `error`). |
| `bedrock_generate_image` | Generate images from text (Stable Image Ultra, SD3.5 Large, Stable Image Core). Saves PNG locally. |
| `bedrock_edit_image` | Edit or transform a local image with the 13 Stability AI Image Services: inpaint, outpaint, erase, remove the background, find and replace or recolor an object, three upscalers, sketch and structure control, style guide and style transfer. Saves the file locally: PNG by default, WebP for the upscalers. |
| `bedrock_generate_video` | Start async video generation (Luma Ray 2). Output to S3. `start_image_path` and `end_image_path` use local images as the first and last frame. |
| `bedrock_video_status` | Check video generation job progress. |
| `bedrock_embed_similarity` | Embed 2+ texts (Titan, Cohere) and return a cosine-similarity matrix. `images` adds local images for the multimodal models. |

It also has three MCP prompts, ready-made instructions that call these tools:

- `second-opinion` asks another model (default `gpt-astra`) and reports where it agrees and disagrees.
- `compare-models` runs `bedrock_compare` and puts the differences in a table.
- `panel-discussion` runs `bedrock_panel` at a `level` (default `medium`) and reports agreement,
  disagreement and a recommendation.

<details>
<summary><b>Where the estimated cost comes from</b></summary>

`bedrock_ask`, `bedrock_compare`, `bedrock_judge` and `bedrock_panel` end their output with an estimated cost (`Est. cost`), and `bedrock_list_models` shows the price per 1M input and output tokens. The prices are in the `price` field of [`src/data/text-models.json`](src/data/text-models.json), taken from the AWS Price List bulk files for us-east-1 (the `AmazonBedrockFoundationModels` and `AmazonBedrock` offers), read 2026-11-20: on-demand, standard tier, USD. For ids with the `us.` profile prefix the non-global price is used (AWS lists a global price about 10 percent lower). The estimate leaves out cache, batch and long-context pricing and uses the token counts Bedrock reports, so treat it as an estimate and check [AWS Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) for the bill.

</details>

## Supported Models

38 text models from 11 providers, 3 image models, 13 image-editing services, 1 video model and 3
embedding models. They are data in [src/data/](src/data/) (`text-models.json`, `image-models.json`,
`image-edit-models.json`, `video-models.json`, `embedding-models.json`), checked at startup, so you
can add or remove one without touching code. `bedrock_list_models` prints the text models with
aliases, capabilities and prices.

AWS lists every Stability AI image model and image-editing service as Legacy, with end of
life on 2027-05-09. New accounts cannot use Legacy models, so `bedrock_generate_image` and
`bedrock_edit_image` work only for accounts that already use them. The weekly lifecycle
check allows these 16 entries until that date ([`scripts/lifecycle-allow.json`](scripts/lifecycle-allow.json)).

<details>
<summary><b>Text models and their aliases</b></summary>

| Provider | Models | Aliases |
|----------|--------|---------|
| Anthropic | Claude Fable 5.2, Opus 5.6, Sonnet 5.6, Haiku 5.5 (current); Fable 5.1, Opus 5.5 / 4.6, Sonnet 5.5 / 4.6, Haiku 4.5 (previous-gen) | `fable`, `claude-opus`, `claude-sonnet`, `claude-haiku` |
| OpenAI | GPT-6.3 Astra, GPT-6.2 Astra, GPT-6.2 Sol, GPT-6.1 Terra, GPT-6 Luna, GPT-OSS 120B, GPT-OSS 20B | `gpt-6.3-astra`, `gpt-astra`, `gpt-sol`, `gpt-terra`, `gpt-luna`, `gpt-oss`, `gpt-oss-20b` |
| xAI | Grok 4.7 | `grok` |
| Moonshot AI | Kimi K3, Kimi K3.1 Pro - Highspeed | `kimi`, `kimi-k3.1` |
| Mistral | Mistral Large 3, Ministral 3 14B, Magistral Small, Pixtral Large | `mistral-large`, `ministral`, `magistral`, `pixtral` |
| Amazon | Ergo-1.0, Nova Pro, Nova 2 Lite, Nova Lite, Nova Micro | `ergo`, `nova-pro`, `nova2-lite`, `nova-lite`, `nova-micro` |
| Qwen | Qwen3 Coder Next, Qwen3 VL 235B, Qwen3 Next 80B A3B | `qwen-coder`, `qwen-vl`, `qwen-next` |
| DeepSeek | DeepSeek V3.2 | `deepseek` |
| Google | Gemma 4 31B, Gemma 4 26B A4B, Gemma 4 E2B (bedrock-mantle) | `gemma`, `gemma-4-26b`, `gemma-4-e2b` |
| MiniMax | MiniMax M2.5 | `minimax` |
| NVIDIA | Nemotron 3 Super 120B | `nemotron` |

Gemma 4 is served only on Bedrock's OpenAI-compatible `bedrock-mantle` endpoint, not
through Converse, so those entries carry `"api": "mantle"` and the server calls their
Chat Completions API (`https://bedrock-mantle.<region>.api.aws/openai/v1`) instead. Every
text tool works with them, side by side with Converse models in `bedrock_compare` and
`bedrock_judge`. They need `AWS_BEARER_TOKEN_BEDROCK`: AWS also accepts SigV4 on that
endpoint, but this server does not sign mantle requests.

Listed on Bedrock but not in the registry ([`scripts/model-skips.json`](scripts/model-skips.json)
has the full list, with the reasons): older generations, other model types such as rerank and
speech, GLM 5.3 and 5.4, Claude Mythos and the Daybreak
GPT-6 models (access is gated per account; GLM 5.3 and Mythos 5.1 failed the 2026-11-01
probe, GLM 5.4 and Daybreak Blue Sol the 2026-12-22 one), and Grok 4.3 (answers
on bedrock-mantle, but Grok 4.7 supersedes it). AWS lists no Active Meta model.

Bare-tier aliases (`fable`, `claude-opus`, `claude-sonnet`, `claude-haiku`, `gpt-astra`,
`gpt-sol`, `gpt-terra`, `gpt-luna`) track the current model in that tier (`gpt-astra` stays
on GPT-6.2 Astra until GPT-6.3 Astra has passed a live probe); version-pinned
aliases (`fable-5.1`, `claude-opus-5.5`, `claude-sonnet-5.5`, `claude-haiku-4.5`,
`claude-opus-4.6`, `claude-sonnet-4.6`) keep the previous generations reachable. AWS
announced Claude Opus 5.5 on Bedrock on 2026-09-22, Sonnet 5.5 on 2026-09-28, Haiku 5.5 on
2026-10-07, Fable 5.2 on 2026-11-09 and Opus 5.6 and Sonnet 5.6 on 2026-12-21, so the bare
`claude-opus` and `claude-sonnet` resolve to the 5.6 models, `claude-haiku` to Haiku 5.5
and `fable` to Fable 5.2.

GPT-6.3 Astra, Ergo-1.0 and Kimi K3.1 Pro - Highspeed were added from their AWS model cards
without a successful live call: the probe account was rate-limited on each (2026-12-22). They
take no `schema` or `effort`, and get no `temperature`, until a probe confirms it.

</details>

<details>
<summary><b>Temperature and output length</b></summary>

Not every text model takes `temperature`. Anthropic deprecated
`temperature` / `top_p` / `top_k` for Claude Opus 4.7 and later, where a non-default
value returns a 400, so `text-models.json` marks those entries `noTemperature` and this
server omits the parameter for them - the `temperature` argument is accepted but has no
effect. The 5.5 models return the same 400 (probed 2026-10-21), as do Opus 5.6 and Sonnet
5.6 (probed 2026-12-22), and so do GPT-6.1
Terra, Grok 4.7 and Kimi K3 ("This model doesn't support the temperature field",
probed 2026-11-01), Fable 5.2 and GPT-6 Luna (probed 2026-11-10) and GPT-6.2 Astra and Sol
(probed 2026-11-20). Gemma 4 and the other open-weight models take it. Claude Haiku 4.5,
Opus 4.6 and Sonnet 4.6 still honor it, so pin
`claude-sonnet-4.6` or `claude-haiku-4.5` if you need to set it on a Claude model.

The `maxTokens` value in `text-models.json` is the default output cap **this server**
sends when a call omits `max_tokens` - deliberately below the model's own ceiling
(Anthropic documents 128K max output for Fable 5.2 and 5.1 and the 5.6 and 5.5 models, 64K for
Haiku 4.5). Pass `max_tokens` to go higher on a single call.

</details>

<details>
<summary><b>Structured output (<code>schema</code>) and thinking depth (<code>effort</code>)</b></summary>

`schema` on `bedrock_ask` and `bedrock_compare` sends a JSON schema as Converse
`outputConfig.textFormat`, so the reply is JSON that matches it, shown pretty-printed.
Object schemas need `"additionalProperties": false`; Bedrock rejects numeric and string
length constraints (`minimum`, `maxLength` and the like) with a 400. Probed on every
registry model except GPT-6.3 Astra, Ergo-1.0 and Kimi K3.1 (2026-10-21, and 2026-11-01,
2026-11-10, 2026-11-20 and 2026-12-22 for the models added then): all 10 Claude models, GPT-6.2
Astra and Sol, GPT-6.1 Terra, GPT-6 Luna, both GPT-OSS models, Grok 4.7, Kimi K3, Mistral Large 3,
Ministral 3, all three Qwen3 models, DeepSeek V3.2, MiniMax M2.5, Nemotron 3 Super and the
three Gemma 4 models accept it (`structured_output` in `bedrock_list_models`; for Gemma it
is sent as Chat Completions `response_format`). Nova and Pixtral answer "This
model doesn't support the outputConfig field", and Magistral Small accepts the field but
ignores the schema, so this server refuses the call before it is billed. GPT-OSS puts a
stray character before its JSON (`B{...}`); the reply parser skips anything before the
first brace.

`effort` (`low`, `medium`, `high`, `xhigh`, `max`) sets the thinking depth and token
spend through Converse `outputConfig.effort`. Every Claude model except Haiku 4.5 takes
it, and so do GPT-6.1 Terra, Grok 4.7 and Kimi K3 (probed 2026-11-01), GPT-6 Luna (probed
2026-11-10) and GPT-6.2 Astra and Sol (probed 2026-11-20). Gemma 4
takes `low` to `xhigh` as Chat Completions `reasoning_effort` and answers `max` with a
400 ("not supported with this model"). Claude
Opus 5.5 and 5.6, Sonnet 5.6 and Haiku 5.5 default to `medium`, the other Claude models to
`high`. On
2026-10-21, "How many primes are below 100?" cost Haiku 5.5 3 output tokens at `low`
and 60 at `max`, with the same answer. `bedrock_ask` rejects `effort` for a model that
does not take it; `bedrock_compare`, `bedrock_judge` and `bedrock_panel` apply it only to the
models that do, so one value can tune the Claude answers in a mixed list.

</details>

<details>
<summary><b>Image models</b></summary>

| Model | Alias | Region |
|-------|-------|--------|
| Stable Image Ultra (default) | `stable-ultra` | us-west-2 |
| Stable Diffusion 3.5 Large | `sd3.5` | us-west-2 |
| Stable Image Core | `stable-core` | us-west-2 |

Stability models take an **aspect ratio**, not pixel dimensions. The `width` and
`height` arguments only select the closest supported ratio (`1:1`, `16:9`, `9:16`,
`3:2`, `2:3`, `4:5`, `5:4`, `21:9`, `9:21`); the model picks the output pixels. The
size reported by `bedrock_generate_image` is read back out of the saved PNG, so it
is the real output size rather than what you asked for.

</details>

<details>
<summary><b>Image editing: the 13 operations and what each needs</b></summary>

`bedrock_edit_image` takes a local PNG, JPEG or WebP (`image_path`) and an `operation`.
Each operation is one of Stability AI's image services, called through its US inference
profile (`us.stability.*`) from us-west-2.

| Operation | Service | Needs besides the image | Also takes |
|-----------|---------|-------------------------|------------|
| `inpaint` | Stable Image Inpaint | `prompt` | `mask_path`, `grow_mask` |
| `outpaint` | Stable Image Outpaint | one of `left`, `right`, `up`, `down` (pixels) | `prompt`, `creativity` |
| `erase` | Stable Image Erase Object | - | `mask_path`, `grow_mask` |
| `remove-background` | Stable Image Remove Background | - | - |
| `search-replace` | Stable Image Search and Replace | `prompt`, `search_prompt` | `grow_mask` |
| `search-recolor` | Stable Image Search and Recolor | `prompt`, `select_prompt` | `grow_mask` |
| `upscale-fast` | Stable Image Fast Upscale | - | - |
| `upscale-conservative` | Stable Image Conservative Upscale | `prompt` | `creativity` |
| `upscale-creative` | Stable Image Creative Upscale | `prompt` | `creativity` |
| `control-sketch` | Stable Image Control Sketch | `prompt` | `control_strength` |
| `control-structure` | Stable Image Control Structure | `prompt` | `control_strength` |
| `style-guide` | Stable Image Style Guide | `prompt` | `fidelity`, `aspect_ratio` |
| `style-transfer` | Stable Image Style Transfer | `style_image_path` | `prompt`, `composition_fidelity`, `style_strength`, `change_strength` |

Most also take `negative_prompt`, `seed` and `style_preset`, and all of them take
`output_format` (`png`, `jpeg` or `webp`). Keep the upscalers on `webp`, their default: their PNG
can pass Bedrock's 16 MB response limit. A field the operation does
not take, or a missing required one, is refused before the call is billed. Without
`mask_path`, `inpaint` and `erase` use the input image's alpha channel as the mask. Only
PNG, JPEG and WebP files are read and sent, so a mistyped path never ships some other
local file to Bedrock. Each call is billed per image; Conservative and Creative Upscale
cost several times more than the other services
([AWS Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)).

</details>

<details>
<summary><b>Video</b></summary>

| Model | Alias | Duration | Resolution | Region |
|-------|-------|----------|------------|--------|
| Luma Ray 2 | `luma-ray`, `ray2` | 5s or 9s | 720p | us-west-2 |

The output S3 bucket must be in us-west-2 (same region as the model). `start_image_path`
and `end_image_path` make the video start or end on a local JPEG or PNG (512x512 to
4096x4096 pixels); the images are checked before the job is started.

</details>

<details>
<summary><b>Embeddings</b></summary>

| Model | Alias | Dimensions |
|-------|-------|------------|
| Amazon Titan Text Embeddings V2 | `titan-v2` | 1024 |
| Amazon Titan Multimodal Embeddings | `titan-multimodal` | 1024 |
| Cohere Embed v4 | `cohere` | 1536 |

`bedrock_embed_similarity` takes `texts`, and `images` (local JPEG or PNG paths) for the two
multimodal models, `titan-multimodal` and `cohere`; `titan-v2` embeds text only and refuses
an image before any call. At least 2 inputs and at most 50 across both lists, and the
matrix labels an image by its file name. Cohere Embed v4 images can be up to 5 MB; WebP is
not read. Text-only input to Titan Multimodal behaves like `titan-v2` at the same 1024
dimensions. The Cohere
Embed v3 aliases (`cohere-en`, `cohere-multi`) now resolve to Embed v4, which covers
English and multilingual text. Titan embeds one text per request, so this server sends
8 at a time.

</details>

<details>
<summary><b>How the catalog stays current</b></summary>

Amazon Nova Canvas/Reel and Titan Image were removed when AWS marked them
end-of-life (Nova Canvas and Nova Reel EOL 2026-09-30). Apart from the 16 Stability
entries, the registry only ships ACTIVE models: AWS blocks new customers from Legacy ones. `npm run lifecycle` checks every
registry id against AWS's public lifecycle page (no credentials needed), and CI runs it
weekly and on every registry change. `npm run new-models` does the opposite check: it
lists the Bedrock model cards that the catalog neither has nor has skipped on purpose
(in [`scripts/model-skips.json`](scripts/model-skips.json)), and a weekly CI job opens or
updates one issue with them.

The 26 text models in the 2026-10-18 [benchmark](#benchmark) answered every call. Since then,
Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5 and, in 0.7.0, twelve models from OpenAI, xAI, Moonshot AI, Google, MiniMax, NVIDIA, Mistral and Qwen joined the registry, while the
five models AWS moved to Legacy on 2026-09-30 (Llama 4 Maverick and Scout, Llama 3.3 70B,
Devstral 2, DeepSeek R1) left it. 0.7.0 also dropped Claude Opus 4.8 and 4.7 and
Mistral Small. 0.8.0 added Claude Fable 5.2, GPT-6 Astra and GPT-6 Luna and dropped Fable 5, and
0.9.0 moved to GPT-6.2 Astra and GPT-6.2 Sol. 0.10.0 moved to Claude Opus 5.6 and Sonnet 5.6,
dropped Opus 5 and Sonnet 5, and added GPT-6.3 Astra, Amazon Ergo-1.0 and Kimi K3.1 Pro -
Highspeed.

</details>

You can also pass any valid Bedrock model ID directly. Note: many foundation models require a cross-region inference profile (`us.` prefix) for on-demand invocation - the registry uses the working form for each model.

> **Model availability varies by region and account.** The registry IDs are verified working in `us-east-1`, except the three that were rate-limited when they were added (2026-12-22), but individual models may not be enabled in your region or granted to your account. Models you can't access return a clear error (per-model in `bedrock_compare`); the rest still work. `bedrock_doctor` shows which ones answer on your account.

## Install

You need Node.js 22 or later (Node 20 reached end of life on 2026-04-30; CI runs 22, 24 and 26) and
an AWS account. The server is on npm as
[`bedrock-multi-model-mcp`](https://www.npmjs.com/package/bedrock-multi-model-mcp) and in the
[MCP Registry](https://registry.modelcontextprotocol.io/) as
`io.github.Sagargupta16/bedrock-multi-model-mcp`. Your client starts it with `npx`, so there is
nothing to clone or build.

The Claude Code and Codex commands below were run on 2026-12-31. The other entries follow each
client's own documentation of that day, linked in its section.

<details open>
<summary><b>Claude Code</b></summary>

```bash
claude mcp add --scope user bedrock -- npx -y bedrock-multi-model-mcp
```

Started from a terminal, Claude Code [passes your shell's environment](https://code.claude.com/docs/en/env-vars)
to the server, so a key or profile that is set there is enough. To keep the settings with the
server instead, name them:

```bash
claude mcp add --scope user bedrock \
  --env AWS_REGION=us-east-1 \
  --env AWS_BEARER_TOKEN_BEDROCK=ABSK... \
  -- npx -y bedrock-multi-model-mcp
```

That stores the key as plain text in `~/.claude.json`. The same entry, written by hand:

```json
{
  "mcpServers": {
    "bedrock": {
      "command": "npx",
      "args": ["-y", "bedrock-multi-model-mcp"],
      "env": {
        "AWS_BEARER_TOKEN_BEDROCK": "ABSK...",
        "AWS_REGION": "us-east-1"
      }
    }
  }
}
```

`claude mcp list` says `Connected` when the server runs. In a folder that you have not opened with
Claude Code yet it says `Not checked`: run `claude` there once.

In the Claude desktop app, `AWS_BEARER_TOKEN_BEDROCK` from your environment does not reach the server.
On Windows the server then reads it from your user environment, where `setx` puts it. Elsewhere, put it
in the entry as above.

</details>

<details>
<summary><b>Claude Desktop</b></summary>

**With the bundle.** Each GitHub release since 0.9.0 carries `bedrock-multi-model-mcp-<version>.mcpb`, an MCP
Bundle that Claude Desktop and other MCPB hosts install in one click, with no Node setup or config file to edit. Download it from the
[releases page](https://github.com/Sagargupta16/bedrock-multi-model-mcp/releases) and open it. The install
dialog asks for the Bedrock API key (leave it empty to use your AWS credential chain), the region, the
output folder and the files folder. To build it yourself, run `npm run pack:mcpb`: it builds, then writes
the file into the repo root, with its version taken from `package.json`.

**With the config file.** Settings, Developer, Edit Config opens
[`claude_desktop_config.json`](https://modelcontextprotocol.io/docs/develop/connect-local-servers):

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "bedrock": {
      "command": "npx",
      "args": ["-y", "bedrock-multi-model-mcp"],
      "env": {
        "AWS_BEARER_TOKEN_BEDROCK": "ABSK...",
        "AWS_REGION": "us-east-1",
        "BEDROCK_MCP_OUTPUT_DIR": "C:\\Users\\you\\bedrock-images"
      }
    }
  }
}
```

Quit Claude Desktop completely and start it again to load the change.

Set `BEDROCK_MCP_OUTPUT_DIR` explicitly for Desktop: on Windows it spawns the server
from a write-protected directory (`C:\Windows\System32`), so the default "save next to
cwd" behavior cannot apply and generated images fall back to `~/bedrock-images/`.

</details>

<details>
<summary><b>Codex</b></summary>

```bash
codex mcp add bedrock -- npx -y bedrock-multi-model-mcp
```

Codex [hands a server only the variables you name](https://learn.chatgpt.com/docs/extend/mcp) and
stops a tool call after 60 seconds. A panel or a judge can take longer, so complete the entry in
`~/.codex/config.toml`:

```toml
[mcp_servers.bedrock]
command = "npx"
args = ["-y", "bedrock-multi-model-mcp"]
env_vars = ["AWS_BEARER_TOKEN_BEDROCK", "AWS_PROFILE", "AWS_REGION"]
tool_timeout_sec = 300
```

`codex mcp get bedrock` shows what Codex read.

</details>

<details>
<summary><b>Grok Build (formerly Cursor)</b></summary>

Agents Window: put this in [`~/.cursor/mcp.json`](https://docs.grok.com/build/agents-window/mcp),
or in `.cursor/mcp.json` of one project.

```json
{
  "mcpServers": {
    "bedrock": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "bedrock-multi-model-mcp"],
      "env": {
        "AWS_BEARER_TOKEN_BEDROCK": "${env:AWS_BEARER_TOKEN_BEDROCK}",
        "AWS_REGION": "us-east-1"
      }
    }
  }
}
```

[Terminal UI](https://docs.grok.com/build/features/mcp-servers):

```bash
grok mcp add bedrock -- npx -y bedrock-multi-model-mcp
```

The Terminal UI also loads the servers in `~/.claude.json`, so one that you added to Claude Code is
already there.

</details>

<details>
<summary><b>GitHub Copilot (VS Code and Copilot CLI)</b></summary>

Both read [`~/.copilot/mcp-config.json`](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).
In VS Code, **Chat: Open Customizations**, **MCP Servers**, **Add Server** with the destination
**Copilot Global** writes the same file.

```json
{
  "mcpServers": {
    "bedrock": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "bedrock-multi-model-mcp"],
      "env": {
        "AWS_BEARER_TOKEN_BEDROCK": "${AWS_BEARER_TOKEN_BEDROCK}",
        "AWS_REGION": "us-east-1"
      },
      "tools": ["*"]
    }
  }
}
```

[Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)
hands a server only `PATH` and a few system variables, so every AWS variable you use has to be in
`env`. For one project, put the same block in `.mcp.json` at its root.

</details>

<details>
<summary><b>Gemini CLI</b></summary>

Put this in [`~/.gemini/settings.json`](https://geminicli.com/docs/tools/mcp-server/), or in
`.gemini/settings.json` of one project.

```json
{
  "mcpServers": {
    "bedrock": {
      "command": "npx",
      "args": ["-y", "bedrock-multi-model-mcp"],
      "env": {
        "AWS_BEARER_TOKEN_BEDROCK": "$AWS_BEARER_TOKEN_BEDROCK",
        "AWS_REGION": "us-east-1"
      }
    }
  }
}
```

Gemini CLI removes variables with `TOKEN` or `KEY` in their name before it starts a server, unless
they are listed in `env`.

</details>

<details>
<summary><b>Another MCP client</b></summary>

Any client that starts a local (stdio) server works: the command is `npx`, the arguments are `-y` and
`bedrock-multi-model-mcp`. If the client does not pass your environment on, name the AWS variables in
its `env` block. An empty key is ignored, but text that the client did not fill in, such as
`${AWS_BEARER_TOKEN_BEDROCK}`, is sent as if it were the key: leave the line out when you sign in
another way.

</details>

<details>
<summary><b>From source</b></summary>

To change the server or pin it to a local build, clone and build it, then point the MCP
config at `node /path/to/bedrock-multi-model-mcp/dist/index.js` instead of `npx`:

```bash
git clone https://github.com/Sagargupta16/bedrock-multi-model-mcp.git
cd bedrock-multi-model-mcp
npm install
npm run build
```

</details>

## Sign In to AWS

Set one of these where your client starts the server. The key comes first when both are there.

Most Bedrock models need no request: AWS subscribes your account at the first call, if your identity
has the AWS Marketplace permissions. Claude models older than Opus 4.7 also ask once for your use
case. [Request access to models](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html)
has the details.

<details open>
<summary><b>Bedrock API key (works for every model)</b></summary>

Set `AWS_BEARER_TOKEN_BEDROCK`. The AWS SDK reads it and sends it as `Authorization: Bearer`, ahead of any IAM credentials. A set-but-empty value (for example an MCP config passing `"${AWS_BEARER_TOKEN_BEDROCK}"` from a client whose own environment lacks the variable) is ignored, so the IAM chain answers instead of every call failing with "the `token` is not defined".

The console makes [two kinds](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys.html). A
short-term key lasts up to 12 hours and works only in the Region where you made it, so one from
us-east-1 does not reach the image and video models in us-west-2. A long-term key lasts until the date
you choose, and AWS recommends it only for trying things out.

</details>

<details>
<summary><b>AWS profile</b></summary>

Set `AWS_PROFILE` to the name of a profile in `~/.aws/config` or `~/.aws/credentials`. Every model
works this way except Gemma 4, whose `bedrock-mantle` endpoint this server reaches only with the
Bedrock API key.

</details>

<details>
<summary><b>SSO (IAM Identity Center)</b></summary>

Set the profile up once with [`aws configure sso`](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html).
Then sign in, and set `AWS_PROFILE` to the same name:

```bash
aws sso login --profile <name>
```

Sign in again when the session has ended. Gemma 4 needs the Bedrock API key.

</details>

<details>
<summary><b>Access keys or a role</b></summary>

Set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN` as well when the keys are
temporary. On a machine or container with an IAM role there is nothing to set: the AWS SDK finds it
([order of the sources](https://docs.aws.amazon.com/sdk-for-javascript/v3/developer-guide/setting-credentials-node.html)).
Gemma 4 needs the Bedrock API key.

</details>

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AWS_REGION` | `us-east-1` | AWS region for Bedrock API calls |
| `AWS_DEFAULT_REGION` | - | Fallback region, used only when `AWS_REGION` is unset |
| `AWS_BEARER_TOKEN_BEDROCK` | - | Bedrock API Key bearer token (recommended). On Windows, when the MCP client passes it empty or not at all (the Claude desktop app does not pass the user's key on), the server reads it from the user environment (`HKCU\Environment`) |
| `AWS_ACCESS_KEY_ID` | - | AWS access key (if not using bearer token/SSO) |
| `AWS_SECRET_ACCESS_KEY` | - | AWS secret key (if not using bearer token/SSO) |
| `AWS_SESSION_TOKEN` | - | AWS session token, for temporary access keys |
| `AWS_PROFILE` | - | Named AWS profile from `~/.aws/config` or `~/.aws/credentials` |
| `BEDROCK_MCP_OUTPUT_DIR` | cwd (or `~/bedrock-images` if cwd is not writable) | Default output directory for generated images. Overridden by the `output_dir` tool arg. Directory is auto-created. |
| `BEDROCK_MCP_FILES_ROOT` | the server's working folder | The one folder the `files` option may read from. Paths in `files` are relative to it, and anything outside it is refused. When it is unset and the working folder is a home folder or a drive root, `files` is off until you set it. |

## Usage Examples

Ask in your own words, or name the tool as here. Each section has an example ask, most with the rules of that tool.

<details open>
<summary><b>Ask a single model</b></summary>

```
"Use bedrock_ask to ask kimi to explain Docker in 3 sentences"
```

</details>

<details>
<summary><b>Get JSON that matches a schema</b></summary>

```
"Use bedrock_ask with claude-haiku, effort low, and a schema with category, subcategory and amount_inr: Swiggy order, Mattar Paneer Meal, 203 rupees"
```

</details>

<details>
<summary><b>Compare models</b></summary>

```
"Use bedrock_compare with kimi, nova-pro, and mistral-large: What are the pros and cons of microservices?"
```

`bedrock_compare` runs one full generation per model in the list, and each one is
billed independently - three models is three generations, five is five. This server
adds no markup and sets no rates; billing is entirely AWS Bedrock's, per model and
per token. Current rates: [AWS Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
and, for the Claude models, [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing).

</details>

<details>
<summary><b>Let a judge pick the best answer</b></summary>

```
"Use bedrock_judge with kimi, nova-pro and deepseek: In two sentences, when should a team pick SQS over SNS?"
```

The candidates answer in parallel. The judge (default `claude-opus`, override with
`judge`) then sees the answers shuffled and labeled A, B, C with the model names
removed, scores each from 1 to 10, and names a winner. The tool maps the labels back
to models and returns a ranked table, the judge's reasoning, and every answer. When the
judge supports structured output (the default Opus 5.6 does), the verdict is requested
against a schema whose `winner` can only be one of the labels, so it always parses. Pass
`criteria` to change what is scored and `synthesize: true` to also get one merged
answer. A candidate that fails is listed under **Failed** and the rest are still
judged; if the judge call fails, the answers still come back. Billing is one
generation per candidate plus one for the judge.

</details>

<details>
<summary><b>Run a panel discussion</b></summary>

```
"Use bedrock_panel with nova-pro, kimi and deepseek, roles builder, critic and fact-checker, 2 rounds, summarize with claude-haiku: Should a small team move its cron jobs to Step Functions?"
```

The models speak one after another in the order given, so each one sees what the
earlier ones said; in round 2 and 3 each answers again having read everything so far.
A model's view is a single user message with the question and the turns so far, each
prefixed with the speaker's name in square brackets and its own turns marked `(you)`.
What one model said reaches the next only as that quoted text, never in a system
prompt, where it would carry more weight. `roles` takes one entry per model: a preset
(`critic`, `builder`, `fact-checker`, `devils-advocate`, `simplifier`, `moderator`),
free text up to 200 characters, or `null`. `summarize` names a model that closes with a
short summary of where the panel agrees and disagrees; it is told it is the moderator
and is not on the panel unless it is also in `models`. Without `models`, `level` picks
a panel of three: `cheap` (Nova Micro, Ministral 3 14B, Qwen3 Next 80B A3B), `medium`
(Claude Haiku 5.5, GPT-6 Luna, Mistral Large 3) or `intense` (Claude Fable 5.2, GPT-6.2
Astra, Grok 4.7). The same model may take two seats only in different roles. A model
that fails loses its turn, the next one carries on, and the failure is not mentioned to
it. Turns run sequentially and each is billed: models x rounds generations, plus one for
the summary.

</details>

<details>
<summary><b>Pick models by level</b></summary>

```
"Use bedrock_compare with level cheap: What is the difference between a mutex and a semaphore?"
```

`level` is `cheap`, `medium` or `intense`, the same three presets `bedrock_panel` uses, and works on
`bedrock_ask`, `bedrock_compare` and `bedrock_judge`: `bedrock_ask` uses the first model of the level
(`nova-micro`, `claude-haiku` or `fable`), the others use all three. `model` or `models` wins over `level` in
`bedrock_compare` and `bedrock_judge`; `bedrock_ask` refuses both together. `level` never changes the judge.

</details>

<details>
<summary><b>Add local files to the prompt</b></summary>

```
"Use bedrock_ask with claude-sonnet and files ['src/index.ts']: Summarize what this file does"
```

`files` works on `bedrock_ask`, `bedrock_compare`, `bedrock_judge` and `bedrock_panel`. Paths are relative to
`BEDROCK_MCP_FILES_ROOT` (default the server's working folder), and files outside that folder are refused. Up to
10 text files, 256 KB each and 1 MB in total; names like `.env`, `.npmrc`, `.git-credentials` and private keys,
anything under `.ssh` or `.aws`, network paths (`\\host\share`), binary files and missing files are refused, and
a refusal fails the call before any model is billed. A desktop client can start the server in your home folder:
the default is refused there, so set `BEDROCK_MCP_FILES_ROOT` to a project folder. The content goes to the
model provider, as part of the prompt, and with `conversation_id` it is sent again on each follow-up.

</details>

<details>
<summary><b>Follow up in a conversation</b></summary>

```
"Use bedrock_ask with kimi and conversation_id design-review: Outline a retry policy for an SQS consumer"
"Use bedrock_ask with kimi and conversation_id design-review: Now add a dead-letter queue to that"
```

Calls with the same `conversation_id` send the earlier turns along as context. The id is 1 to 64 letters,
digits, `-` or `_`. Conversations live in the server's memory only: they end 30 minutes after the last turn
or when the server restarts, and hold at most 20 turns. Without `conversation_id` every call stands alone.

</details>

<details>
<summary><b>Check which models work on your account</b></summary>

```
"Use bedrock_doctor"
"Use bedrock_doctor with models nova-pro and kimi"
```

Sends one small billed call (a one-word prompt, at most 32 output tokens) to every text model in the registry, or
only the models you name, and returns a table with `ok`, `throttled` (a rate or quota limit right now),
`denied` (no model access on this account), `invalid` (not in the registry, or not offered in this region) or
`error`, plus latency and a short note. `concurrency` (1 to 8, default 4) sets how many run at once.

</details>

<details>
<summary><b>Generate an image</b></summary>

```
"Use bedrock_generate_image with stable-ultra: A futuristic Tokyo street at night, neon lights, rain"
```

</details>

<details>
<summary><b>Edit an image</b></summary>

```
"Use bedrock_edit_image to remove the background from ./photo.png"
"Use bedrock_edit_image with search-replace on ./street.png: replace the car with a blue pickup truck"
```

</details>

<details>
<summary><b>Generate a video</b></summary>

```
"Use bedrock_generate_video: Closeup of ocean waves crashing on rocks at sunset, s3_uri: s3://my-bucket/videos/"
"Use bedrock_generate_video with start_image_path ./first.png and end_image_path ./last.png: The camera pulls back from the door, s3_uri: s3://my-bucket/videos/"
```

Either keyframe image alone also works.

</details>

<details>
<summary><b>Compare text similarity</b></summary>

```
"Use bedrock_embed_similarity to compare: 'a cat', 'a kitten', 'a car'"
"Use bedrock_embed_similarity with titan-multimodal to compare the text 'a cat' with images ./cat.png and ./car.png"
```

Image inputs need a multimodal model (`titan-multimodal` or `cohere`).

</details>

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/architecture-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/diagrams/architecture-light.svg">
  <img width="880" src="docs/diagrams/architecture-light.svg" alt="How a tool call reaches Bedrock: an MCP client such as Claude Code or Claude Desktop sends JSON-RPC over stdio to the 11 MCP tools of the bedrock-multi-model-mcp server, defined in index.ts with Zod input schemas. bedrock_list_models reads the model registries directly; every other tool calls an API wrapper (converse, image, edit, video or embed), which takes the model's alias, region and request shape from the registries in src/data/*.json, checked with Zod at load. The wrapper sends the request through the Bedrock client, one cached SDK client per region, which authenticates with the bearer token or the IAM credential chain; a cancelled tool call aborts its Bedrock request. Gemma 4 calls go from the wrappers straight to Bedrock's bedrock-mantle endpoint over HTTPS with the bearer token. Converse and embedding calls (InvokeModel) go to Amazon Bedrock in us-east-1, or the region AWS_REGION sets. Image calls (InvokeModel, Stability) and video jobs (StartAsyncInvoke, Luma Ray 2) go to Amazon Bedrock in us-west-2, where the asynchronous video job writes the MP4 to the S3 bucket named by the s3_uri argument. The image wrapper decodes the returned image and saves it as a local PNG file in output_dir, BEDROCK_MCP_OUTPUT_DIR or the working directory.">
</picture>

The spec behind the picture is [`docs/diagrams/architecture.yaml`](docs/diagrams/architecture.yaml), rendered with [orrery](https://github.com/Sagargupta16/orrery).

A tool call resolves its model alias against the registry, picks the request shape and
region from that entry, and sends it through a cached SDK client for that region. The
request carries the MCP call's abort signal, so when the client cancels a tool call (or
gives up on it), the server stops waiting on Bedrock: a Nova Micro call aborted at 400 ms
settled at 412 ms on 2026-11-01, against 6.4 s for the same call left to finish.
`bedrock_generate_video` is the exception, because cancelling a `StartAsyncInvoke` that
was already sent could leave a billed job running with no ARN to track it.

<details>
<summary><b>The files</b></summary>

```
src/
  index.ts          # MCP server - tool registration, stdio transport
  judge.ts          # bedrock_judge - blind labels, judge prompt, verdict parsing
  panel.ts          # bedrock_panel - roles, each model's view of the discussion, rounds, summary
  doctor.ts         # bedrock_doctor - one small call per text model, status per model
  files.ts          # `files` option - root folder, limits, refusals, prompt blocks
  cost.ts           # Estimated cost from the registry `price`
  conversation.ts   # conversation_id - in-memory follow-up turns with size and time limits
  prompts.ts        # MCP prompts: second-opinion, compare-models, panel-discussion
  models.ts         # Loads + validates registry data, resolves aliases
  types.ts          # Zod schemas for model data validation
  bedrock/
    client.ts       # Shared region/auth config, one cached SDK client per region
    converse.ts     # Converse API wrapper (text models), dispatches mantle models
    mantle.ts       # bedrock-mantle Chat Completions wrapper (Gemma 4)
    image.ts        # InvokeModel wrapper (image models)
    edit.ts         # InvokeModel wrapper (Stability image-edit services)
    video.ts        # Async invoke wrapper (video models), Luma Ray 2 keyframes
    embed.ts        # InvokeModel wrapper (embeddings, text and image inputs) + cosine similarity
  data/
    text-models.json       # Text model registry (data, not code)
    image-models.json      # Image model registry
    image-edit-models.json # Image-edit service registry (operation, required and optional fields)
    video-models.json      # Video model registry
    embedding-models.json  # Embedding model registry
scripts/
  call-tool.mjs     # Minimal stdio MCP client: list tools or call one
  benchmark.mjs     # Latency benchmark across every text model
  check-lifecycle.mjs # Fails if a registry model is Legacy or EOL on AWS's lifecycle page
  check-new-models.mjs # Lists Bedrock model cards the catalog neither has nor skips on purpose
  lifecycle-allow.json # Legacy models kept until their end-of-life date
  model-skips.json  # Model cards deliberately not in the catalog, with the reason
  pack-mcpb.mjs     # Builds the one-click .mcpb bundle (npm run pack:mcpb)
  build_pictures.py # Draws the two animated pictures of this README (docs/readme/)
mcpb/
  manifest.json     # Bundle manifest; its version is stamped from package.json at pack time
```

</details>

<details>
<summary><b>Which Bedrock API each kind of model uses</b></summary>

Model definitions are data, kept in `src/data/*.json` and validated against Zod schemas at load time, so the catalog can be updated without changing logic. The build copies these JSON files into `dist/data/`.

- **Text**: Uses the [Converse API](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html) - unified interface across the text models, except Gemma 4, which uses bedrock-mantle Chat Completions
- **Image**: Uses [InvokeModel](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_InvokeModel.html) with the Stability request format (prompt and aspect ratio)
- **Image editing**: Uses InvokeModel with the [Stability AI Image Services](https://docs.aws.amazon.com/bedrock/latest/userguide/stable-image-services.html) request format (base64 input image plus per-service fields)
- **Video**: Uses [StartAsyncInvoke](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_StartAsyncInvoke.html) - requires S3 bucket for output

</details>

<details>
<summary><b>Design decisions</b></summary>

| Decision | Why |
|----------|-----|
| Converse API for every text model on bedrock-runtime | One request and response shape across ten providers, so adding a text model is a JSON entry, not a new code path. |
| Gemma 4 through bedrock-mantle, behind the same options | Gemma 4 has no Converse API. Its requests are built by the same `buildConverseInput` (option checks, output cap, temperature rules) and only the transport changes, so compare and judge mix it with Converse models. |
| Model catalog as JSON + Zod | A malformed or half-edited registry fails at startup, not on the first call. Capabilities are a closed enum, so a typo like `tool-use` is rejected at load. |
| Per-model `noTemperature` flag | Claude Opus 4.7 and later, GPT-6.x, Grok 4.7 and Kimi K3 return a 400 for `temperature`; the flag drops the parameter for them, and for the newest models until a probe shows that they take it. |
| Measured `effort` and `structured_output` flags | Each was probed live on the registry models (the three rate-limited on 2026-12-22 stay unflagged), so an unsupported option fails with the list of models that take it, before a billed call. Ids outside the registry pass through for Bedrock to judge. |
| Cached SDK client per region | Text and embeddings run in `AWS_REGION`, while the Stability and Luma models are only served from us-west-2. |
| `Promise.allSettled` in `bedrock_compare` | One model without access, or one throttled call, reports its own error while the rest still answer. |
| Blind, shuffled answers in `bedrock_judge` | LLM judges favor answers by position and by name. The judge sees only labels in a random order, and the tool maps them back to models afterwards. |
| Cancelled calls abort the Bedrock request | A client that gave up on a tool call should not leave the server waiting on, and paying for, an answer nobody reads. Video starts are left alone, since a cancelled start could leave a billed job with no ARN. |
| Weekly lifecycle check | AWS blocks new customers from Legacy models months before their EOL date, so `scripts/check-lifecycle.mjs` compares the registry with AWS's lifecycle page every week and on every registry change. |
| Image size read from the saved PNG | Stability models take an aspect ratio and choose the pixels, so echoing the requested size back would be wrong. |
| Edit services as data, checked before the call | Each service's required and optional fields live in `image-edit-models.json`, so `bedrock_edit_image` refuses a missing or unsupported field before Bedrock bills the image. |
| Input files checked by their first bytes | `bedrock_edit_image` reads local paths, so only a file that starts like a PNG, JPEG or WebP is sent to Bedrock. |
| Region from the job ARN is validated | The region picks the request host, so an unchecked value from a crafted ARN could send the signed request to another server. |

</details>

## Benchmark

Every text model in the registry on 2026-10-18 (the 0.5.0 catalog), same prompts, same
machine, one run of [`scripts/benchmark.mjs`](scripts/benchmark.mjs). Eleven of these
models have since left the registry (0.7.0, 0.8.0 and 0.10.0 in the [changelog](CHANGELOG.md)). The latency
includes the network round trip from that machine to the region, so read it as a ranking within
this run rather than a figure for your own setup. Raw per-call data is in
[docs/benchmark/results.json](docs/benchmark/results.json); rerun it on your own account
with `npm run benchmark` (every call is billed at the model's normal rate).
`node scripts/benchmark.mjs --from <file>` renders the table from saved data, but with the names of
today's registry: a model that has left it is then listed by its bare id.

<details>
<summary><b>The table: 26 models, measured 2026-10-18</b></summary>

<!-- benchmark:start -->
Measured 2026-10-18 in us-east-1 by `scripts/benchmark.mjs`: 2 prompts x 3 runs per model, temperature 0 where accepted, 256-token output cap. 26 of 26 models answered, 156 of 156 calls succeeded. Latency is the median client wall-clock time for the whole call, sorted fastest first. "Hit cap" counts answers cut off at 256 tokens, which also caps their token counts.

| Model | Provider | Median latency (s) | Median output tokens | Median output tokens/s | Hit cap | OK |
| --- | --- | --- | --- | --- | --- | --- |
| Nova Lite | Amazon | 1.13 | 56 | 50 | 0 | 6/6 |
| Nova Micro | Amazon | 1.18 | 59 | 46 | 0 | 6/6 |
| Mistral Large 3 (675B) | Mistral | 1.25 | 61 | 50 | 0 | 6/6 |
| Qwen3 Coder Next | Qwen | 1.29 | 71 | 37 | 0 | 6/6 |
| Llama 4 Maverick 17B | Meta | 1.35 | 87 | 65 | 0 | 6/6 |
| Llama 4 Scout 17B | Meta | 1.36 | 99 | 71 | 0 | 6/6 |
| Nova Pro | Amazon | 1.49 | 61 | 43 | 0 | 6/6 |
| GPT-OSS 20B | OpenAI | 1.50 | 206 | 114 | 2 | 6/6 |
| Llama 3.3 70B Instruct | Meta | 1.52 | 107 | 66 | 0 | 6/6 |
| Nova 2 Lite | Amazon | 1.55 | 80 | 53 | 0 | 6/6 |
| GPT-OSS 120B | OpenAI | 1.82 | 152 | 88 | 1 | 6/6 |
| Devstral 2 (123B) | Mistral | 1.88 | 63 | 35 | 0 | 6/6 |
| Pixtral Large | Mistral | 2.06 | 85 | 42 | 0 | 6/6 |
| Claude Sonnet 4.6 | Anthropic | 2.10 | 77 | 36 | 0 | 6/6 |
| Qwen3 VL 235B | Qwen | 2.15 | 58 | 28 | 0 | 6/6 |
| Mistral Small | Mistral | 2.31 | 98 | 42 | 0 | 6/6 |
| DeepSeek R1 | DeepSeek | 2.35 | 256 | 109 | 6 | 6/6 |
| Claude Haiku 4.5 | Anthropic | 2.38 | 179 | 71 | 3 | 6/6 |
| Claude Opus 4.7 | Anthropic | 2.40 | 98 | 39 | 0 | 6/6 |
| Claude Sonnet 5 | Anthropic | 2.69 | 98 | 36 | 0 | 6/6 |
| Claude Opus 4.8 | Anthropic | 2.79 | 111 | 39 | 0 | 6/6 |
| Claude Opus 4.6 | Anthropic | 3.42 | 80 | 24 | 0 | 6/6 |
| Claude Fable 5 | Anthropic | 4.18 | 134 | 30 | 0 | 6/6 |
| Claude Opus 5 | Anthropic | 4.46 | 154 | 30 | 1 | 6/6 |
| DeepSeek V3.2 | DeepSeek | 4.60 | 55 | 13 | 0 | 6/6 |
| Claude Fable 5.1 | Anthropic | 5.61 | 127 | 21 | 0 | 6/6 |
<!-- benchmark:end -->

</details>

## Try a tool without an MCP client

[`scripts/call-tool.mjs`](scripts/call-tool.mjs) spawns the built server over stdio, the
same way Claude Code does, and calls one tool with AWS credentials from your shell:

```bash
npm run build
node scripts/call-tool.mjs                       # list the tools
node scripts/call-tool.mjs bedrock_ask '{"model":"nova-micro","prompt":"Say hi"}'
```

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `The provided model identifier is invalid.` | The ID does not resolve on Bedrock - usually a missing `us.` cross-region inference profile prefix, or a model that is not offered in your region. | Use a registry alias (`bedrock_list_models`), or add the `us.` prefix to the full ID. |
| `` `temperature` is deprecated for this model. `` | A Claude 4.7-or-later model was reached without a registry entry, so the server sent its default `temperature` of 0.7. Anthropic deprecated `temperature` / `top_p` / `top_k` for Claude Opus 4.7 and later, and a non-default value returns a 400 there. Earlier models (Haiku 4.5, Opus 4.6, Sonnet 4.6) still accept it. | Call it through a registered alias, or add a registry entry with `"noTemperature": true` in `src/data/text-models.json`. |
| `<model> does not support structured output` / `does not take effort` | This server's registry says the model rejects that option (measured 2026-10-21 and 2026-11-01). | Pick a model from the list in the message, or drop `schema` / `effort`. |
| `This model doesn't support the outputConfig field.` | A model outside the registry rejected `schema` or `effort`. | Drop the option for that model. |
| `This model doesn't support the temperature field.` | A model outside the registry that takes no `temperature` (GPT-6.x, Grok and Kimi do this) got the server's default 0.7. | Call it through a registered alias, or add a registry entry with `"noTemperature": true`. |
| `Could not load credentials from any providers` | No bearer token reached the server (or it was empty) and no IAM credentials resolved. | Put the real token in the MCP config's `env`, or configure an AWS profile, SSO or IAM role. |
| `AccessDeniedException` | The model is not open to your account yet: the AWS Marketplace permissions are missing, a Claude model older than Opus 4.7 still wants the use-case form, or AWS gives access to that model case by case. | Go through [Request access to models](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html), then try again after a few minutes. |
| `bedrock_video_status` reports `Failed` | Bedrock returns the reason on the job itself. | Read the `Reason:` line printed under the status and fix what it names. |

Error strings are surfaced verbatim from Bedrock. Note that the `temperature` one is a
registry gap in this server, not an IAM or model-access problem - there is nothing to
fix in AWS for it.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, the two required checks, and the rules
for adding a model (registry data + a test assertion + a live probe of the model ID).
Security issues go through the private route in [SECURITY.md](SECURITY.md), not a public
issue.

## License

MIT
