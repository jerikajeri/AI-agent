from flask import Flask, render_template, jsonify, request

from services.crm_service import get_clients, update_client


app = Flask(__name__)


# ==========================================================
# HOME / CRM DASHBOARD
# ==========================================================

@app.route("/")
def index():

    clients = get_clients()

    # ------------------------------------------------------
    # CONVERT DATAFRAME TO DICTIONARY RECORDS
    # ------------------------------------------------------

    if clients is not None and not clients.empty:

        client_records = clients.to_dict(
            orient="records"
        )

    else:

        client_records = []

    # ------------------------------------------------------
    # DASHBOARD STATISTICS
    # ------------------------------------------------------

    total_clients = len(client_records)

    contacted_clients = sum(
        1
        for client in client_records
        if str(
            client.get("status", "")
        ).strip().lower()
        in [
            "contacted",
            "interested",
            "follow-up",
            "follow up"
        ]
    )

    pending_clients = sum(
        1
        for client in client_records
        if str(
            client.get("status", "")
        ).strip().lower()
        in [
            "pending",
            "new",
            "not contacted",
            ""
        ]
    )

    interested_clients = sum(
        1
        for client in client_records
        if str(
            client.get("status", "")
        ).strip().lower()
        == "interested"
    )

    # ------------------------------------------------------
    # SEND DATA TO HTML
    # ------------------------------------------------------

    return render_template(
        "index.html",

        clients=client_records,

        total_clients=total_clients,

        contacted_clients=contacted_clients,

        pending_clients=pending_clients,

        interested_clients=interested_clients
    )


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.route("/health")
def health():

    return jsonify({
        "status": "healthy",
        "service": "Zenvro AI Calling CRM"
    })


# ==========================================================
# MAKE CALL
# ==========================================================

@app.route("/make-call/<client_id>", methods=["POST"])
def make_call_route(client_id):

    try:

        # --------------------------------------------------
        # IMPORT TWILIO SERVICE
        # --------------------------------------------------

        from services.twilio_service import make_call


        # --------------------------------------------------
        # GET CLIENTS
        # --------------------------------------------------

        clients = get_clients()

        if clients is None or clients.empty:

            return jsonify({
                "success": False,
                "message": "No clients found"
            }), 404


        # --------------------------------------------------
        # FIND CLIENT
        # --------------------------------------------------

        client = clients[
            clients["id"].astype(str)
            == str(client_id)
        ]


        if client.empty:

            return jsonify({
                "success": False,
                "message": "Client not found"
            }), 404


        # --------------------------------------------------
        # CONVERT CLIENT TO DICTIONARY
        # --------------------------------------------------

        client_data = client.iloc[0].to_dict()


        # --------------------------------------------------
        # GET CLIENT PHONE
        # --------------------------------------------------

        phone = str(
            client_data.get("phone", "")
        ).strip()


        if not phone:

            return jsonify({
                "success": False,
                "message": "Client phone number is missing"
            }), 400


        # --------------------------------------------------
        # DEBUG INFORMATION
        # --------------------------------------------------

        print("\n" + "=" * 50)

        print(" ZENVRO AI CALL")

        print("=" * 50)

        print("Client ID :", client_id)

        print("Client    :", client_data.get("name"))

        print("Business  :", client_data.get("business"))

        print("Phone     :", phone)

        print("=" * 50)


        # --------------------------------------------------
        # MAKE TWILIO CALL
        #
        # IMPORTANT:
        # twilio_service.make_call() expects:
        #
        #     make_call(phone, client_id)
        #
        # --------------------------------------------------

        result = make_call(
            phone,
            client_id
        )


        # --------------------------------------------------
        # GET CALL SID
        # --------------------------------------------------

        call_sid = getattr(
            result,
            "sid",
            None
        )


        # --------------------------------------------------
        # RETURN SUCCESS
        # --------------------------------------------------

        return jsonify({

            "success": True,

            "message":
                "Call started successfully",

            "client_id":
                client_id,

            "phone":
                phone,

            "call_sid":
                call_sid

        })


    except Exception as e:

        print("\nCall error:", str(e))

        return jsonify({

            "success": False,

            "message": str(e)

        }), 500


# ==========================================================
# UPDATE CLIENT
# ==========================================================

@app.route(
    "/update-client/<client_id>",
    methods=["POST"]
)
def update_client_route(client_id):

    try:

        # --------------------------------------------------
        # GET JSON DATA
        # --------------------------------------------------

        data = request.get_json() or {}


        # --------------------------------------------------
        # UPDATE CRM
        # --------------------------------------------------

        update_client(

            client_id=client_id,

            requirement=
                data.get("requirement"),

            proposal_sent=
                data.get("proposal_sent"),

            form_sent=
                data.get("form_sent"),

            status=
                data.get("status"),

            follow_up=
                data.get("follow_up")

        )


        # --------------------------------------------------
        # SUCCESS RESPONSE
        # --------------------------------------------------

        return jsonify({

            "success": True,

            "message":
                "Client updated successfully"

        })


    except Exception as e:

        print(
            "\nUpdate error:",
            str(e)
        )

        return jsonify({

            "success": False,

            "message": str(e)

        }), 500


# ==========================================================
# RUN SERVER
# ==========================================================

if __name__ == "__main__":

    print("\n" + "=" * 50)

    print(" ZENVRO TECHNOLOGY")

    print(" AI CALLING CRM")

    print("=" * 50)


    print("\nCRM Dashboard:")

    print(
        "http://127.0.0.1:5000"
    )


    print("\nHealth Check:")

    print(
        "http://127.0.0.1:5000/health"
    )


    print(
        "\nStarting Flask server...\n"
    )


    app.run(

        host="0.0.0.0",

        port=5000,

        debug=True

    )