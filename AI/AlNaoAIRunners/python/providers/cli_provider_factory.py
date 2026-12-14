"""Sceglie il provider dal valore del modello: "<provider>:<modello>" (es. claude:claude-sonnet-4-6).

Provider via CLI: claude, gemini, copilot, kiro, antigravity (e fake per i test).
Provider via API, eseguiti dentro il worker: claude-sdk (Claude Agent SDK), gemini-api (Gemini API).
I pacchetti degli SDK vengono importati solo quando il provider viene eseguito.
"""

from python.config import settings
from python.providers.abstract_cli_provider import AbstractCLIProvider
from python.providers.antigravity_cli_provider import AntigravityCLIProvider
from python.providers.claude_cli_provider import ClaudeCLIProvider
from python.providers.claude_sdk_provider import ClaudeSDKProvider
from python.providers.copilot_cli_provider import CopilotCLIProvider
from python.providers.fake_cli_provider import FakeCLIProvider
from python.providers.gemini_api_provider import GeminiAPIProvider
from python.providers.gemini_cli_provider import GeminiCLIProvider
from python.providers.kiro_cli_provider import KiroCLIProvider

PROVIDERS: dict[str, type[AbstractCLIProvider]] = {
    "claude": ClaudeCLIProvider,
    "gemini": GeminiCLIProvider,
    "copilot": CopilotCLIProvider,
    "antigravity": AntigravityCLIProvider,
    "kiro": KiroCLIProvider,
    "kiro-cli": KiroCLIProvider,
    "fake": FakeCLIProvider,
    "claude-sdk": ClaudeSDKProvider,
    "gemini-api": GeminiAPIProvider,
}


class CLIProviderFactory:
    @staticmethod
    def get_provider(model_name: str) -> AbstractCLIProvider:
        if ":" in model_name:
            provider, model = model_name.split(":", 1)
            provider_class = PROVIDERS.get(provider.strip().lower())
            if provider_class is None:
                raise ValueError(f"Provider sconosciuto: '{provider}' (modello '{model_name}')")
            if provider_class is FakeCLIProvider and not settings().enable_fake_provider:
                raise ValueError("Il provider fake è disattivato: imposta ENABLE_FAKE_PROVIDER=true nel .env")
            return provider_class(model)

        # valori senza prefisso (piani creati con le prime versioni)
        m = model_name.lower()
        if "copilot" in m or "gpt-5" in m or "gpt-4" in m:
            return CopilotCLIProvider(model_name)
        if "gemini" in m:
            return GeminiCLIProvider(model_name)
        if "antigravity" in m:
            return AntigravityCLIProvider(model_name)
        if "kiro" in m:
            return KiroCLIProvider(model_name)
        return ClaudeCLIProvider(model_name)
