// ==========================================================
// ZENVRO AI CALLING CRM
// JAVASCRIPT
// ==========================================================


// ==========================================================
// SHOW MESSAGE
// ==========================================================

function showMessage(message, type = "success") {

    const messageBox = document.getElementById("messageBox");

    if (!messageBox) {
        alert(message);
        return;
    }

    messageBox.style.display = "block";

    messageBox.className = "message " + type;

    messageBox.textContent = message;


    // Automatically hide after 5 seconds

    setTimeout(function () {

        messageBox.style.display = "none";

    }, 5000);
}



// ==========================================================
// MAKE CLIENT CALL
// ==========================================================

async function makeClientCall(clientId) {

    const button = document.getElementById(
        `call-btn-${clientId}`
    );


    // Disable button while calling

    if (button) {

        button.disabled = true;

        button.innerHTML = "☎ Calling...";

    }


    showMessage(
        "Starting AI call...",
        "success"
    );


    try {

        const response = await fetch(
            `/make-call/${clientId}`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                }
            }
        );


        // Convert response to JSON

        const data = await response.json();


        // --------------------------------------------------
        // SUCCESS
        // --------------------------------------------------

        if (response.ok && data.success) {

            showMessage(
                `Call started successfully. Call SID: ${data.call_sid || "N/A"}`,
                "success"
            );


            if (button) {

                button.innerHTML = "✓ Calling";

            }

        }


        // --------------------------------------------------
        // ERROR
        // --------------------------------------------------

        else {

            showMessage(
                data.message || "Unable to start the call.",
                "error"
            );


            if (button) {

                button.disabled = false;

                button.innerHTML = "☎ Call";

            }

        }

    }

    catch (error) {

        console.error(
            "Call error:",
            error
        );


        showMessage(
            "Unable to connect to the Flask server.",
            "error"
        );


        if (button) {

            button.disabled = false;

            button.innerHTML = "☎ Call";

        }

    }

}



// ==========================================================
// EDIT CLIENT
// ==========================================================

function editClient(clientId) {

    const row = findClientRow(clientId);

    if (!row) {

        showMessage(
            "Client row not found.",
            "error"
        );

        return;

    }


    const cells = row.querySelectorAll("td");


    // Column positions:
    //
    // 0 = ID
    // 1 = Name
    // 2 = Business
    // 3 = Phone
    // 4 = Requirement
    // 5 = Status
    // 6 = Proposal
    // 7 = Form
    // 8 = Follow-up
    // 9 = Action


    const currentRequirement =
        cells[4]?.innerText.trim() || "";


    const currentStatus =
        cells[5]?.innerText.trim() || "";


    const currentProposal =
        cells[6]?.innerText
            .toLowerCase()
            .includes("sent");


    const currentForm =
        cells[7]?.innerText
            .toLowerCase()
            .includes("sent");


    const currentFollowUp =
        cells[8]?.innerText.trim() || "";


    // ------------------------------------------------------
    // ASK FOR NEW VALUES
    // ------------------------------------------------------

    const requirement =
        prompt(
            "Enter client requirement:",
            currentRequirement
        );


    if (requirement === null) {
        return;
    }


    const status =
        prompt(
            "Enter status (Pending / Contacted / Interested / Follow-up):",
            currentStatus
        );


    if (status === null) {
        return;
    }


    const proposalSent =
        confirm(
            "Has the proposal been sent?"
        );


    const formSent =
        confirm(
            "Has the form been sent?"
        );


    const followUp =
        prompt(
            "Enter follow-up date:",
            currentFollowUp
        );


    if (followUp === null) {
        return;
    }


    updateClient(
        clientId,
        requirement,
        proposalSent,
        formSent,
        status,
        followUp
    );

}



// ==========================================================
// FIND CLIENT ROW
// ==========================================================

function findClientRow(clientId) {

    const button =
        document.getElementById(
            `call-btn-${clientId}`
        );


    if (!button) {
        return null;
    }


    return button.closest("tr");

}



// ==========================================================
// UPDATE CLIENT
// ==========================================================

async function updateClient(
    clientId,
    requirement,
    proposalSent,
    formSent,
    status,
    followUp
) {

    showMessage(
        "Updating client...",
        "success"
    );


    try {

        const response = await fetch(
            `/update-client/${clientId}`,
            {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    requirement: requirement,

                    proposal_sent:
                        proposalSent ? "Yes" : "No",

                    form_sent:
                        formSent ? "Yes" : "No",

                    status: status,

                    follow_up: followUp

                })

            }
        );


        const data =
            await response.json();


        if (
            response.ok &&
            data.success
        ) {

            showMessage(
                "Client updated successfully.",
                "success"
            );


            // Reload dashboard
            // so the new values are displayed

            setTimeout(function () {

                location.reload();

            }, 800);

        }

        else {

            showMessage(
                data.message ||
                "Failed to update client.",
                "error"
            );

        }

    }

    catch (error) {

        console.error(
            "Update error:",
            error
        );


        showMessage(
            "Unable to connect to the Flask server.",
            "error"
        );

    }

}



// ==========================================================
// NAVIGATION
// ==========================================================

document.addEventListener(
    "DOMContentLoaded",
    function () {

        const navItems =
            document.querySelectorAll(
                ".nav-item"
            );


        navItems.forEach(function (item) {

            item.addEventListener(
                "click",
                function () {

                    navItems.forEach(
                        function (nav) {

                            nav.classList.remove(
                                "active"
                            );

                        }
                    );


                    this.classList.add(
                        "active"
                    );

                }
            );

        });

    }
);
