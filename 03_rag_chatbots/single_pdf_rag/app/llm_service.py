import os

from dotenv import load_dotenv
from langchain_google_genai import (
    ChatGoogleGenerativeAI,
)
from pydantic import ValidationError

from app.schemas import (
    GeneratedAnswer,
    PromptPackage,
)


load_dotenv(override=True)

LLM_MODEL_NAME = "gemini-3.6-flash"


def get_llm() -> ChatGoogleGenerativeAI:
    """
    Create the Gemini chat model using the API key
    stored in the .env file.
    """

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY was not found in .env."
        )

    return ChatGoogleGenerativeAI(
        model=LLM_MODEL_NAME,
        google_api_key=api_key,
        
    )


def generate_answer(
    prompt_package: PromptPackage,
) -> GeneratedAnswer:
    """
    Generate and validate a structured answer from Gemini.
    """

    llm = get_llm()

    structured_llm = llm.with_structured_output(
        schema=GeneratedAnswer,
        method="json_schema",
        include_raw=True,
    )

    messages = [
        (
            "system",
            prompt_package.system_prompt,
        ),
        (
            "human",
            prompt_package.user_prompt,
        ),
    ]

    try:
        result = structured_llm.invoke(messages)

    except Exception as error:
        raise RuntimeError(
            "Gemini API call failed: "
            f"{type(error).__name__}: {error}"
        ) from error

    parsing_error = result.get(
        "parsing_error"
    )

    if parsing_error is not None:
        raise RuntimeError(
            "Gemini structured-output parsing failed: "
            f"{type(parsing_error).__name__}: "
            f"{parsing_error}"
        )

    parsed_response = result.get("parsed")

    if parsed_response is None:
        raise RuntimeError(
            "Gemini returned no parsed structured output."
        )

    if isinstance(
        parsed_response,
        GeneratedAnswer,
    ):
        generated_answer = parsed_response
    else:
        generated_answer = (
            GeneratedAnswer.model_validate(
                parsed_response
            )
        )

    available_labels = {
        source.label
        for source in prompt_package.sources
    }

    invalid_labels = [
        label
        for label
        in generated_answer.cited_source_labels
        if label not in available_labels
    ]

    if invalid_labels:
        raise RuntimeError(
            "Gemini cited unavailable source labels: "
            f"{invalid_labels}"
        )

    return generated_answer