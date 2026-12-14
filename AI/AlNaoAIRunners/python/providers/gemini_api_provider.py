"""Provider "gemini-api:<modello>": Gemini via API (SDK google-genai), senza la CLI.

Ciclo agentico con function calling: il modello chiede uno strumento (leggi, scrivi, modifica,
cerca, esegui comando), il runner lo esegue con WorkspaceTools (confinato nel workspace) e gli
restituisce il risultato, finché il modello risponde senza chiamate o finisce AGENT_MAX_TURNS.

- chiave: GEMINI_API_KEY nel .env (o nell'ambiente);
- rate limit / quota: l'API risponde 429 RESOURCE_EXHAUSTED, riconosciuto senza cercare nel testo;
- timeout e stop: controllati tra una chiamata e l'altra e dentro run_command;
- il contenuto di ogni risposta del modello viene rimandato intero (comprese le "thought
  signature" dei modelli Gemini 3), come fa l'SDK nel suo function calling automatico.
"""

import time

from python.agent_tools import DECLARATIONS, WorkspaceTools
from python.config import settings
from python.providers.abstract_cli_provider import AbstractCLIProvider, CLIResult

SYSTEM_INSTRUCTION = (
    "Sei un agente di sviluppo software che lavora in un repository locale. Usa gli strumenti per "
    "leggere e modificare i file e per eseguire i comandi necessari (test, build). Tutti i percorsi "
    "sono relativi alla cartella di lavoro. Quando hai finito rispondi con un riassunto di cosa hai fatto, "
    "senza chiamare altri strumenti."
)


class GeminiAPIProvider(AbstractCLIProvider):
    name = "gemini-api"

    def __init__(self, model_name: str | None = None, client_factory=None):
        super().__init__(model_name or "gemini-2.5-flash")
        self.client_factory = client_factory

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        raise NotImplementedError("gemini-api non esegue un comando esterno: usa execute()")

    def _client(self, types_module):
        if self.client_factory:
            return self.client_factory()
        from google import genai

        cfg = settings()
        http_options = types_module.HttpOptions(timeout=cfg.gemini_request_timeout_seconds * 1000)
        # senza api_key esplicita il client legge GEMINI_API_KEY / GOOGLE_API_KEY dall'ambiente
        return genai.Client(api_key=cfg.gemini_api_key or None, http_options=http_options)

    def execute(self, prompt, log_cb, cwd=None, timeout_seconds=None, should_cancel=None, resume_session_id=None):
        start = time.monotonic()

        def elapsed() -> float:
            return round(time.monotonic() - start, 3)

        def failure(code: int, stderr: str, text: str = "", **flags) -> CLIResult:
            return CLIResult(code=code, stdout=text, stderr=stderr, text=text, duration_seconds=elapsed(), **flags)

        try:
            from google.genai import errors, types
        except ImportError:
            return failure(127, "Pacchetto google-genai non installato: pip install google-genai")

        cfg = settings()
        deadline = start + timeout_seconds if timeout_seconds else None
        tools = WorkspaceTools(
            cwd or ".",
            log_cb,
            should_cancel=should_cancel,
            remaining_seconds=lambda: (deadline - time.monotonic()) if deadline else None,
        )
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=d["name"], description=d["description"], parameters_json_schema=d["parameters"])
                for d in DECLARATIONS
            ])],
            # il ciclo lo gestisce il runner: ogni strumento passa dai suoi controlli
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        contents = [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]
        log_cb(f"EXEC API: Gemini {self.model_name} (max {cfg.agent_max_turns} turni, strumenti nel workspace {cwd})")

        try:
            client = self._client(types)
        except Exception as e:  # chiave mancante o configurazione non valida
            return failure(1, f"Client Gemini non creato: {e}")

        input_tokens = output_tokens = 0
        for turn in range(1, cfg.agent_max_turns + 1):
            if should_cancel and should_cancel():
                return failure(1, "[STOP] fermato su richiesta dell'utente", cancelled=True)
            if deadline and time.monotonic() > deadline:
                return failure(1, f"[TIMEOUT] fermato dopo {timeout_seconds:.0f} secondi", timed_out=True)
            try:
                response = client.models.generate_content(model=self.model_name, contents=contents, config=config)
            except errors.APIError as e:
                # 429 RESOURCE_EXHAUSTED = quota o rate limit: il runner lo tratta come WAITING_CREDITS
                return failure(1, f"Errore Gemini API {e.code} {e.status}: {e.message}")

            usage = response.usage_metadata
            if usage:
                input_tokens += usage.prompt_token_count or 0
                output_tokens += usage.candidates_token_count or 0
            if not response.candidates or response.candidates[0].content is None:
                reason = response.candidates[0].finish_reason if response.candidates else "nessuna risposta"
                return failure(1, f"Gemini non ha restituito contenuto (motivo: {reason})")

            contents.append(response.candidates[0].content)
            calls = response.function_calls or []
            if not calls:
                text = response.text or ""
                log_cb(f"Gemini ha finito in {turn} turni, token: {input_tokens} in ingresso, {output_tokens} in uscita")
                summary = f"{text}\n\n[Gemini API: {turn} turni, token {input_tokens} in / {output_tokens} out]"
                return CLIResult(code=0, stdout=summary, stderr="", text=text, duration_seconds=elapsed())

            parts = []
            for call in calls:
                result, is_error = tools.call(call.name, dict(call.args or {}))
                parts.append(types.Part.from_function_response(
                    name=call.name, response={"error": result} if is_error else {"result": result}, id=call.id
                ))
            contents.append(types.Content(role="user", parts=parts))

        return failure(1, f"Raggiunto il limite di {cfg.agent_max_turns} turni (AGENT_MAX_TURNS) senza una risposta finale")
