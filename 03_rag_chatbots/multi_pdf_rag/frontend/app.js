(() => {
    "use strict";

    const UPLOAD_ENDPOINT = "/upload";
    const CHAT_ENDPOINT = "/ask";
    const HEALTH_ENDPOINT = "/health";

    const chatForm =
        document.getElementById("chatForm");

    const questionInput =
        document.getElementById("questionInput");

    const sendButton =
        document.getElementById("sendButton");

    const chatMessages =
        document.getElementById("chatMessages");

    const onlineStatus =
        document.getElementById("onlineStatus");

    const formNote =
        document.getElementById("formNote");

    const pdfInput =
        document.getElementById("pdfInput");

    const uploadButton =
        document.getElementById("uploadButton");

    const documentStatus =
        document.getElementById("documentStatus");

    let activeDocumentIds = [];


    function scrollToBottom() {
        chatMessages.scrollTop =
            chatMessages.scrollHeight;
    }


    function setChatEnabled(enabled) {
        questionInput.disabled = !enabled;
        sendButton.disabled = !enabled;

        questionInput.placeholder = enabled
            ? "Ask a question about the selected PDF..."
            : "Upload a PDF before asking questions...";
    }


    function createAssistantRow(
        text,
        isError = false,
        sources = []
    ) {
        const row =
            document.createElement("div");

        row.className =
            "message-row assistant-row";

        const messageClass = isError
            ? "message assistant-message error-message"
            : "message assistant-message";

        row.innerHTML = `
            <div class="message-avatar">P</div>

            <div class="${messageClass}">
                <p></p>
            </div>
        `;

        row.querySelector("p").textContent =
            text;

        const message =
            row.querySelector(".message");

        if (
            Array.isArray(sources)
            && sources.length > 0
        ) {
            const sourcesContainer =
                document.createElement("div");

            sourcesContainer.className =
                "sources";

            const heading =
                document.createElement("strong");

            heading.textContent = "Sources";

            sourcesContainer.appendChild(
                heading
            );

            sources.forEach((source) => {
                const item =
                    document.createElement("div");

                item.className =
                    "source-item";

                item.textContent =
                    `${source.document_name} — `
                    + `Page ${source.page_number}`;

                sourcesContainer.appendChild(
                    item
                );
            });

            message.appendChild(
                sourcesContainer
            );
        }

        chatMessages.appendChild(row);
        scrollToBottom();
    }


    function addUserMessage(text) {
        const row =
            document.createElement("div");

        row.className =
            "message-row user-row";

        row.innerHTML = `
            <div class="message user-message">
                <p></p>
            </div>
        `;

        row.querySelector("p").textContent =
            text;

        chatMessages.appendChild(row);
        scrollToBottom();
    }


    function addTypingIndicator() {
        const row =
            document.createElement("div");

        row.className =
            "message-row assistant-row";

        row.innerHTML = `
            <div class="message-avatar">P</div>

            <div class="message assistant-message">
                <div class="typing-dots">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;

        chatMessages.appendChild(row);
        scrollToBottom();

        return row;
    }


    async function uploadPdfs(files) {
        const selectedFiles = Array.from(files);

        if (selectedFiles.length === 0) {
            return;
        }

        if (selectedFiles.length > 10) {
            documentStatus.className =
                "document-status error";

            documentStatus.textContent =
                "You can upload a maximum of 10 PDFs.";

            return;
        }

        const formData = new FormData();

        selectedFiles.forEach((file) => {
            formData.append(
                "files",
                file
            );
        });

        uploadButton.disabled = true;
        setChatEnabled(false);

        documentStatus.className =
            "document-status";

        documentStatus.textContent =
            `Uploading and indexing `
            + `${selectedFiles.length} PDFs...`;

        try {
            const response = await fetch(
                UPLOAD_ENDPOINT,
                {
                    method: "POST",
                    body: formData
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail
                    || "PDF upload failed."
                );
            }

            activeDocumentIds = data.map(
                (document) => document.document_id
            );

            const totalPages = data.reduce(
                (total, document) => (
                    total + document.page_count
                ),
                0
            );

            const totalChunks = data.reduce(
                (total, document) => (
                    total + document.chunk_count
                ),
                0
            );

            const filenames = data.map(
                (document) => document.filename
            );

            chatMessages.innerHTML = "";

            documentStatus.className =
                "document-status ready";

            documentStatus.textContent =
                `${data.length} PDFs · `
                + `${totalPages} pages · `
                + `${totalChunks} chunks`;

            setChatEnabled(true);

            formNote.textContent =
                "PDFs indexed successfully. "
                + "You can now search across them.";

            createAssistantRow(
                `${data.length} PDFs were processed successfully:\n`
                + filenames
                    .map((name) => `• ${name}`)
                    .join("\n")
                + "\n\nQuestions will be searched across all selected PDFs."
            );

            questionInput.focus();

        } catch (error) {
            activeDocumentIds = [];

            documentStatus.className =
                "document-status error";

            documentStatus.textContent =
                error.message;

            setChatEnabled(false);

        } finally {
            uploadButton.disabled = false;
            pdfInput.value = "";
        }
    }

    async function askQuestion(question) {
        const response = await fetch(
            CHAT_ENDPOINT,
            {
                method: "POST",
                headers: {
                    "Content-Type":
                        "application/json"
                },
                body: JSON.stringify({
                    document_ids: activeDocumentIds,
                    question: question
                })
            }
        );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail
                || "The request failed."
            );
        }

        return data;
    }


    uploadButton.addEventListener(
        "click",
        () => {
            pdfInput.click();
        }
    );


    pdfInput.addEventListener(
        "change",
        () => {
            if (pdfInput.files.length > 0) {
                uploadPdfs(
                    pdfInput.files
                );
            }
        }
    );


    chatForm.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            if (activeDocumentIds.length === 0) {
                formNote.textContent =
                    "Please upload a PDF first.";

                formNote.classList.add(
                    "error"
                );

                return;
            }

            const question =
                questionInput.value.trim();

            if (question.length < 3) {
                return;
            }

            addUserMessage(question);

            questionInput.value = "";
            setChatEnabled(false);

            const typingRow =
                addTypingIndicator();

            try {
                const response =
                    await askQuestion(question);

                typingRow.remove();

                createAssistantRow(
                    response.answer,
                    response.status
                        === "generation_error",
                    response.sources
                );

            } catch (error) {
                typingRow.remove();

                createAssistantRow(
                    error.message,
                    true
                );

            } finally {
                setChatEnabled(true);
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


    async function checkHealth() {
        try {
            const response = await fetch(
                HEALTH_ENDPOINT,
                {
                    cache: "no-store"
                }
            );

            if (!response.ok) {
                throw new Error();
            }

            onlineStatus.classList.remove(
                "offline"
            );

            onlineStatus.lastChild.textContent =
                "Online";

        } catch {
            onlineStatus.classList.add(
                "offline"
            );

            onlineStatus.lastChild.textContent =
                "Offline";
        }
    }


    setChatEnabled(false);
    checkHealth();

    setInterval(
        checkHealth,
        30000
    );
})();