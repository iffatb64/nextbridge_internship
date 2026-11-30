const chatForm = document.getElementById("chatForm");
const questionInput = document.getElementById("questionInput");
const chatMessages = document.getElementById("chatMessages");
const sendButton = document.getElementById("sendButton");


function scrollToLatestMessage() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}


function createMessage(type, text) {
    const message = document.createElement("div");

    message.classList.add(
        "message",
        type === "user"
            ? "user-message"
            : "assistant-message"
    );

    const paragraph = document.createElement("p");
    paragraph.textContent = text;

    message.appendChild(paragraph);

    return message;
}


function addUserMessage(question) {
    const message = createMessage(
        "user",
        question
    );

    chatMessages.appendChild(message);
    scrollToLatestMessage();
}


function addAssistantResponse(response) {
    const message = createMessage(
        "assistant",
        response.answer
    );

    if (
        Array.isArray(response.sources)
        && response.sources.length > 0
    ) {
        const sourcesContainer =
            document.createElement("div");

        sourcesContainer.classList.add("sources");

        const heading = document.createElement("strong");
        heading.textContent = "Sources";

        sourcesContainer.appendChild(heading);

        response.sources.forEach((source) => {
            const sourceItem =
                document.createElement("div");

            sourceItem.classList.add("source-item");

            sourceItem.textContent =
                `Section ${source.section_number} — `
                + `${source.section_title}`;

            sourcesContainer.appendChild(sourceItem);
        });

        message.appendChild(sourcesContainer);
    }

    const statusElement =
        document.createElement("div");

    statusElement.classList.add("response-status");

    const readableStatus = {
        answered: "Answered",
        out_of_scope: "Out of scope",
        insufficient_context: "Insufficient context",
        generation_error: "Generation error"
    };

    statusElement.textContent =
        `Status: ${
            readableStatus[response.status]
            || response.status
            || "Unknown"
        }`;

    message.appendChild(statusElement);

    chatMessages.appendChild(message);
    scrollToLatestMessage();
}


function addErrorMessage(text) {
    const message = createMessage(
        "assistant",
        text
    );

    message.classList.add("error-message");

    chatMessages.appendChild(message);
    scrollToLatestMessage();
}


async function askQuestion(question) {
    const response = await fetch("/ask", {
        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            question: question
        })
    });

    let responseData;

    try {
        responseData = await response.json();
    } catch {
        throw new Error(
            "The server returned an unreadable response."
        );
    }

    if (!response.ok) {
        let errorMessage =
            "The chatbot request failed.";

        if (typeof responseData.detail === "string") {
            errorMessage = responseData.detail;
        }

        throw new Error(errorMessage);
    }

    return responseData;
}


chatForm.addEventListener(
    "submit",
    async (event) => {
        event.preventDefault();

        const question =
            questionInput.value.trim();

        if (question.length < 3) {
            addErrorMessage(
                "Please enter a valid question."
            );

            return;
        }

        addUserMessage(question);

        questionInput.value = "";
        sendButton.disabled = true;
        sendButton.textContent = "Thinking...";

        try {
            const response =
                await askQuestion(question);

            addAssistantResponse(response);
        } catch (error) {
            addErrorMessage(
                error.message
                || "An unexpected error occurred."
            );
        } finally {
            sendButton.disabled = false;
            sendButton.textContent = "Send";
            questionInput.focus();
        }
    }
);


questionInput.addEventListener(
    "keydown",
    (event) => {
        if (
            event.key === "Enter"
            && !event.shiftKey
        ) {
            event.preventDefault();
            chatForm.requestSubmit();
        }
    }
);