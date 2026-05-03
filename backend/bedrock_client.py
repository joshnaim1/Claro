"""Shared Amazon Bedrock client with retry-once logic.

Provides a single `call_bedrock()` function used by the Diagnosis and
Transformation agents. The boto3 client is initialised once at module level
so every caller shares the same connection.
"""

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, ReadTimeoutError


# ---------------------------------------------------------------------------
# Module-level Bedrock runtime client (shared across all callers)
# ---------------------------------------------------------------------------
bedrock_client = boto3.client(
    service_name="bedrock-runtime",
    region_name="us-east-1",
    config=Config(
        read_timeout=120,      # 2 minutes for long transformations
        connect_timeout=10,
        retries={"max_attempts": 0},  # We handle retries ourselves
    ),
)


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------
class BedrockError(Exception):
    """Raised when a Bedrock API call fails after one retry."""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def call_bedrock(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 4096,
) -> str:
    """Call Bedrock ``client.converse()`` with retry-once-on-failure.

    Uses model ``anthropic.claude-sonnet-4-5`` in ``us-east-1``.

    Parameters
    ----------
    system_prompt:
        The system-level instruction for the model.
    user_message:
        The user-facing content to send to the model.
    max_tokens:
        Maximum number of tokens in the response (default 4096).

    Returns
    -------
    str
        The text content from the assistant's response.

    Raises
    ------
    BedrockError
        If the API call fails on both the initial attempt and the single retry.
    """
    for attempt in range(2):
        try:
            response = bedrock_client.converse(
                modelId="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                messages=[{"role": "user", "content": [{"text": user_message}]}],
                system=[{"text": system_prompt}],
                inferenceConfig={"temperature": 0.3, "maxTokens": max_tokens},
            )
            return response["output"]["message"]["content"][0]["text"]
        except (ClientError, ReadTimeoutError) as e:
            if attempt == 0:
                continue  # Retry once
            raise BedrockError(
                f"Bedrock is temporarily unavailable. Please try again in a moment. (Details: {e})"
            ) from e
