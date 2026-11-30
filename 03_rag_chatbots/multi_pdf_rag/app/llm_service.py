from functools import lru_cache

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)
from langchain_ollama import ChatOllama

from app.config import (
    OLLAMA_BASE_URL,
    OLLAMA_CHAT_MODEL,
)
from app.schemas import (
    GeneratedAnswer,
    PromptPackage,
)


@lru_cache(maxsize=1)
def get_llm() -> ChatOllama:
    """
    Return the locally running Ollama chat model.
    """

    return ChatOllama(
        model=OLLAMA_CHAT_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0,
        keep_alive="10m",
        validate_model_on_init=True,
    )


def generate_answer(
    prompt_package: PromptPackage,
) -> GeneratedAnswer:
    """
    Generate and validate a structured answer
    using the local Ollama model.
    """

    llm = get_llm()

    structured_llm = llm.with_structured_output(
        schema=GeneratedAnswer,
        method="json_schema",
        include_raw=True,
    )

    messages = [
        SystemMessage(
            content=prompt_package.system_prompt
        ),
        HumanMessage(
            content=prompt_package.user_prompt
        ),
    ]

    try:
        result = structured_llm.invoke(
            messages
        )

        parsing_error = result.get(
            "parsing_error"
        )

        parsed = result.get(
            "parsed"
        )

        raw = result.get(
            "raw"
        )

        if parsing_error is not None:
            print("\n" + "=" * 70)
            print("OLLAMA STRUCTURED OUTPUT ERROR")
            print(f"Parsing error: {parsing_error}")
            print(f"Raw response: {raw}")
            print("=" * 70 + "\n")

            raise RuntimeError(
                "Ollama returned an invalid "
                "structured response."
            )

        if parsed is None:
            print("\n" + "=" * 70)
            print("OLLAMA EMPTY STRUCTURED RESPONSE")
            print(f"Raw response: {raw}")
            print("=" * 70 + "\n")

            raise RuntimeError(
                "Ollama returned no parsed answer."
            )

        return GeneratedAnswer.model_validate(
            parsed
        )

    except RuntimeError:
        raise

    except Exception as error:
        raise RuntimeError(
            "Ollama could not generate a validated "
            f"answer using '{OLLAMA_CHAT_MODEL}'. "
            f"Original error: {error}"
        ) from error