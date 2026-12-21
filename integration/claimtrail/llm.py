"""The AI model ClaimTrail's agents use, built with Pydantic AI.
Gemini -> a second Gemini model -> OpenAI (backup) as ONE model: Pydantic AI's FallbackModel tries the next one
if a model fails. The keys are read from the .env file in the project folder (GEMINI_API_KEY, optional OPENAI_API_KEY).
When the AI service is busy or says "too many requests", the call waits a little and tries again.
"""
import asyncio
import os
import threading
import time
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai.exceptions import ModelRateLimitError, ModelServerError, ModelUnavailableError
from pydantic_ai.models.fallback import FallbackModel
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.settings import ModelSettings

# Loads the AI keys from the project's .env file into the environment (they are never printed).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# Which AI models to use, in the order they are tried. Can be changed in .env.
GEMINI_MODELS = [os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"), os.getenv("GEMINI_BACKUP_MODEL", "gemini-3.5-flash-lite")]
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
GEMINI_KEY, OPENAI_KEY = os.getenv("GEMINI_API_KEY"), os.getenv("OPENAI_API_KEY")
READY = bool(GEMINI_KEY or OPENAI_KEY)
NO_KEY = "No AI key set. Put GEMINI_API_KEY in the .env file, then restart: python start_integration.py"
# Give up on a call after 30 seconds (then the next model is tried), so a run never hangs.
SETTINGS = ModelSettings(timeout=30)
# Seconds to wait before each new try when the AI service is busy or rate-limited.
RETRY_WAITS = [5, 10, 20, 30]
# The errors worth a new try: too many requests (429), busy (503), other server errors.
RETRYABLE = (ModelRateLimitError, ModelUnavailableError, ModelServerError)


# Builds the AI model once: Gemini first, then the backup Gemini, then OpenAI (only the ones that have a key).
@cache
def model():
    if not READY:
        raise RuntimeError(NO_KEY)
    chain = []
    if GEMINI_KEY:
        provider = GoogleProvider(api_key=GEMINI_KEY)
        chain += [GoogleModel(name, provider=provider) for name in GEMINI_MODELS]
    if OPENAI_KEY:
        chain.append(OpenAIChatModel(OPENAI_MODEL))
    return FallbackModel(*chain)


# ONE background event loop runs every AI call. The pipeline reads many e-mails at once from several threads,
# and the model's internet connection must always be used from the same loop.
_loop = asyncio.new_event_loop()
threading.Thread(target=_loop.run_forever, daemon=True).start()


# Sends a prompt to an AI agent and returns its answer; tries again when the AI service is busy or rate-limited.
def run(agent, prompt):
    for wait in RETRY_WAITS + [None]:
        try:
            return asyncio.run_coroutine_threadsafe(agent.run(prompt), _loop).result()
        except (*RETRYABLE, ExceptionGroup) as e:
            if wait is None or not _retryable(e):
                raise
            time.sleep(wait)


# True when the AI failed only because it was busy or rate-limited, so trying again makes sense.
def _retryable(e):
    """FallbackModel wraps the errors of all its models in a group: retry only if every model failed that way."""
    if isinstance(e, ExceptionGroup):
        return all(_retryable(x) for x in e.exceptions)
    return isinstance(e, RETRYABLE)
