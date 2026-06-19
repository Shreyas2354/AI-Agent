async function sendMessage() {

const input =
    document.getElementById(
        "message-input"
    );

const text =
    input.value.trim();

if (!text) return;

// Show user message

addUserMessage(text);

input.value = "";

try {

    const response =
        await fetch(
            "https://ai-agent-3gpf.onrender.com",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify({
                    message: text
                })
            }
        );

    const data =
        await response.json();

    console.log(
        "BACKEND RESPONSE:",
        data
    );

    // PLAN TOOL OBSERVE

    if (data.steps) {

        data.steps.forEach(step => {

            // PLAN

            if (
                step.type === "plan"
            ) {

                addCard(
                    "🧠 PLAN",
                    step.content,
                    "plan"
                );
            }

            // TOOL

            if (
                step.type === "tool"
            ) {

                addCard(
                    "🛠 TOOL CALL",
                    step.content,
                    "tool"
                );
            }

            // OBSERVE

            if (
                step.type === "observe"
            ) {

                let content =
                    step.content;

                if (
                    typeof content ===
                    "object"
                ) {

                    content =
                        JSON.stringify(
                            content,
                            null,
                            2
                        );
                }

                addCard(
                    "👀 OBSERVATION",
                    content,
                    "observe"
                );
            }

        });
    }

    // FINAL ANSWER

    addCard(
        "🤖 FINAL ANSWER",
        data.answer,
        "answer"
    );

}

catch (error) {

    console.error(error);

    addCard(
        "❌ ERROR",
        "Unable to connect to backend",
        "answer"
    );
}

}

function addCard(
title,
content,
type
) {

const container =
    document.getElementById(
        "chat-container"
    );

const card =
    document.createElement(
        "div"
    );

card.className =
    `agent-card glass ${type}`;

card.innerHTML = `
    <div class="card-title">
        ${title}
    </div>

    <div class="card-content">
        ${content}
    </div>
`;

container.appendChild(
    card
);

container.scrollTop =
    container.scrollHeight;

}

function addUserMessage(text) {

const container =
    document.getElementById(
        "chat-container"
    );

const div =
    document.createElement(
        "div"
    );

div.className =
    "user-message";

div.innerHTML = `
    <div class="user-bubble">
        ${text}
    </div>
`;

container.appendChild(
    div
);

container.scrollTop =
    container.scrollHeight;

}

document
.getElementById(
"message-input"
)
.addEventListener(
"keypress",
function(event) {

    if (
        event.key === "Enter"
    ) {

        sendMessage();
    }

}

);