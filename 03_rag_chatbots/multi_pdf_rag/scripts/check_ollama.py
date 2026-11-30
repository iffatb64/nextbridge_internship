from app.llm_service import get_llm
from app.schemas import GeneratedAnswer


def main() -> None:
    llm = get_llm()

    print("\nPLAIN RESPONSE")
    print("=" * 60)

    plain_response = llm.invoke(
        "Reply only with the word OK."
    )

    print(plain_response.content)

    print("\nSTRUCTURED RESPONSE")
    print("=" * 60)

    structured_llm = llm.with_structured_output(
        schema=GeneratedAnswer,
        method="json_schema",
        include_raw=True,
    )

    result = structured_llm.invoke(
        """
        Return a structured response with:
        answer: Test answer
        cited_source_labels: ["SOURCE_1"]
        has_sufficient_context: true
        """
    )

    print(result)


if __name__ == "__main__":
    main()