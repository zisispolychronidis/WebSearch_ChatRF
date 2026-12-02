"""
web_search.py - AI Tool for ChatRF AI Mode

Gives the LLM (running via local Ollama) the ability to search the live
internet, using Ollama's web search API.
"""

from modules.ai_tools.base import AITool


WEB_SEARCH_URL = "https://ollama.com/api/web_search"


class WebSearchTool(AITool):
    name = "web_search"
    description = (
        "Search the live internet for current information - news, recent events, "
        "prices, sports scores, weather, or anything that may have changed since "
        "training data or that you don't already know. Use this whenever the "
        "operator asks about something current or unfamiliar, rather than guessing."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query. Short and specific, like a search engine query.",
            }
        },
        "required": ["query"],
    }
    enabled = True
    mutates_state = True
    timeout_seconds = 10.0

    def initialize(self):
        try:
            import requests  # noqa: F401
        except ImportError:
            self.logger.warning("web_search: 'requests' not installed - disabling tool")
            self.enabled = False
            return

        self.api_key = self.config.config.get("WebSearch", "api_key", fallback="")
        self.max_results = self.config.config.getint("WebSearch", "max_results", fallback=3)
        self.max_snippet_chars = self.config.config.getint(
            "WebSearch", "max_snippet_chars", fallback=300
        )

        if not self.api_key:
            self.logger.warning("web_search: No [WebSearch] api_key configured - disabling tool")
            self.enabled = False
            return

        # Ollama's search endpoint allows a max of 10 results per request
        self.max_results = max(1, min(self.max_results, 10))

        self.logger.info("web_search tool ready")

    def execute(self, query: str = "", **kwargs):
        import requests

        query = (query or "").strip()
        if not query:
            return "No search query was given."

        try:
            resp = requests.post(
                WEB_SEARCH_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={"query": query, "max_results": self.max_results},
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
        except requests.Timeout:
            self.logger.error("web_search: request timed out")
            return "The web search timed out. Try again or ask something else."
        except requests.HTTPError as e:
            status = e.response.status_code if e.response is not None else "?"
            self.logger.error(f"web_search: HTTP error {status}")
            if status == 401:
                return "Web search failed: the search API key is invalid or expired."
            if status == 429:
                return "Web search failed: rate limit reached, try again shortly."
            return "Web search failed due to a server error."
        except requests.RequestException as e:
            self.logger.error(f"web_search: request failed: {e}")
            return "Could not reach the web search service right now."

        try:
            data = resp.json()
        except ValueError:
            self.logger.error("web_search: response was not valid JSON")
            return "Web search returned an unreadable response."

        results = data.get("results") or []
        if not results:
            return f"No web results were found for '{query}'."

        return self._format_results(query, results)

    def _format_results(self, query: str, results: list) -> str:
        """
        Build a compact, plain-text digest for the LLM's context.
        """
        lines = [f"Web search results for '{query}':"]
        for i, r in enumerate(results[: self.max_results], start=1):
            title = (r.get("title") or "").strip()
            content = (r.get("content") or "").strip().replace("\n", " ")
            if len(content) > self.max_snippet_chars:
                content = content[: self.max_snippet_chars].rsplit(" ", 1)[0] + "..."
            if title:
                lines.append(f"{i}. {title}: {content}")
            else:
                lines.append(f"{i}. {content}")

        return "\n".join(lines)

    def cleanup(self):
        pass
