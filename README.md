# Web Search - ChatRF AI Tool

Lets the LLM in ChatRF's AI Mode search the live internet, using [Ollama's web search API](https://docs.ollama.com/capabilities/web-search). When an operator asks about current news, scores, prices, or anything the model doesn't know, the model can call this tool and answer from the results instead of guessing.

## Privacy note

Your model still runs locally, but **this tool sends the search query text to ollama.com**. Everything else in AI Mode stays on your machine, so enable this knowingly, especially on a repeater where other people's questions end up in those queries.

## Requirements

- ChatRF with AI Mode working
- A free [Ollama account](https://ollama.com) and an API key from https://ollama.com/settings/keys
- `requests` (`pip install requests`, usually already installed)

The API key is for Ollama's hosted search service. It is separate from your local Ollama install and has nothing to do with `ollama_host` / `ollama_port` in `aimode_config.ini`.

## Installation

1. Copy `web_search.py` into `modules/ai_tools/`.
2. Add this to `config/settings/config.ini`:

   ```ini
   [WebSearch]
   api_key = your_ollama_api_key_here
   max_results = 3
   max_snippet_chars = 300
   ```

3. Restart AI Mode. The tool is picked up automatically.

Never commit your real API key to a public repository.

## Configuration

| Key | Default | Description |
|-----|---------|-------------|
| `api_key` | *(none)* | Ollama API key. If empty, the tool disables itself on startup. |
| `max_results` | `3` | Results returned to the LLM per search (clamped to 1-10). |
| `max_snippet_chars` | `300` | Each result's snippet is trimmed to this length to save context. |

## How it works

The LLM sees a single tool, `web_search`, with one argument, `query`. When it calls it, the tool POSTs to `https://ollama.com/api/web_search` and returns a short plain-text digest (title plus trimmed snippet per result). The LLM turns that into the spoken answer. The request times out after 10 seconds so a slow connection can't stall AI Mode.

Failures return a short sentence the LLM can work with (timeout, invalid key, rate limit, unreachable service) rather than raising an error.

## Tips

- **Context length:** search results can be large. Ollama recommends a context of roughly 32k tokens for search-heavy use. If your model has a small context, keep `max_results` and `max_snippet_chars` low.
- **Keep answers short:** tell the model in `config/prompts/system_prompt.txt` to give brief spoken answers, since long answers are tiresome over RF.
- **Rate limits:** each search counts against your Ollama account's usage limits, which is why the tool is marked `mutates_state = True` and shows up clearly in logs.

## Troubleshooting

- **Tool not loading:** check the logs for `web_search:` messages. A missing `api_key` or missing `requests` disables the tool on startup.
- **"API key is invalid or expired":** regenerate the key at https://ollama.com/settings/keys.
- **"Rate limit reached":** wait a bit and try again.
- **Timeouts:** check the machine's internet connection.
