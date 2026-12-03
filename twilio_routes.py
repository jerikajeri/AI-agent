import os
import csv
from datetime import datetime

from flask import Blueprint, request, jsonify
from twilio.twiml.voice_response import VoiceResponse
from twilio.request_validator import RequestValidator
from dotenv import load_dotenv

from services.crm_service import get_clients, update_client
from services.ai_agent import generate_agent_response
from services.twilio_service import make_call

load_dotenv()

twilio_bp = Blueprint("twilio_bp", __name__)

PUBLIC_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"
TEST_PHONE = os.getenv("TEST_PHONE_NUMBER", "")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")

CALL_LOG_FILE = "crm/call_logs.csv"

call_sessions = {}


def validate_twilio_request():

    if os.getenv("VALIDATE_TWILIO_REQUESTS", "false").lower() != "true":
        return True

    validator = RequestValidator(AUTH_TOKEN)

    signature = request.headers.get("X-Twilio-Signature", "")

    return validator.validate(
        request.url,
        request.form,
        signature
    )


def get_customer(client_id):

    clients = get_clients()

    if clients.empty:
        return None

    selected = clients[
        clients["id"].astype(str) == str(client_id)
    ]

    if selected.empty:
        return None

    return selected.iloc[0].to_dict()


def get_session(call_sid):

    return call_sessions.get(call_sid)


def save_call_to_crm(call_sid):

    session = get_session(call_sid)

    if not session or session.get("saved"):
        return

    client_id = session["client_id"]
    transcript = "\n".join(session["transcript"])

    status = session.get("status", "Completed")
    follow_up = session.get("follow_up", "")

    customer = get_customer(client_id)

    old_requirement = ""

    if customer:
        old_requirement = str(
            customer.get("requirement", "") or ""
        )

    if transcript:
        new_requirement = (
            old_requirement
            + "\nAI Call Notes:\n"
            + transcript
        ).strip()

        update_client(
            client_id,
            requirement=new_requirement,
            status=status,
            follow_up=follow_up or None
        )
    else:
        update_client(
            client_id,
            status=status
        )

    os.makedirs("crm", exist_ok=True)

    file_exists = os.path.exists(CALL_LOG_FILE)

    with open(
        CALL_LOG_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "date",
                "client_id",
                "customer_name",
                "phone",
                "call_sid",
                "status",
                "transcript"
            ]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "date": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "client_id": client_id,
            "customer_name": session["name"],
            "phone": session["phone"],
            "call_sid": call_sid,
            "status": status,
            "transcript": transcript
        })

    session["saved"] = True


def make_gather(response, client_id, message):

    gather = response.gather(
        input="speech",
        action=f"{PUBLIC_URL}/twilio/respond?client_id={client_id}",
        method="POST",
        language="en-IN",
        speech_timeout="auto",
        timeout=5,
        action_on_empty_result=True
    )

    gather.say(
        message,
        language="en-IN"
    )


@twilio_bp.route(
    "/api/start-call/<int:client_id>",
    methods=["POST"]
)
def start_customer_call(client_id):

    customer = get_customer(client_id)

    if not customer:
        return jsonify({
            "success": False,
            "message": "Customer not found in CRM."
        }), 404


    if TEST_MODE:

        if not TEST_PHONE:
            return jsonify({
                "success": False,
                "message": "Add TEST_PHONE_NUMBER to your .env file."
            }), 400

        phone_number = TEST_PHONE

    else:

        consent = str(
            customer.get("call_consent", "")
        ).strip().lower()

        if consent not in ["yes", "true", "1"]:
            return jsonify({
                "success": False,
                "message": "Customer call consent is not recorded."
            }), 403

        phone_number = str(
            customer.get("phone", "")
        ).strip()

    if not phone_number.startswith("+"):
        return jsonify({
            "success": False,
            "message": "Phone number must include country code."
        }), 400

    try:

        call_sid = make_call(
            phone_number,
            client_id
        )

        update_client(
            client_id,
            status="Calling"
        )

        return jsonify({
            "success": True,
            "message": "Call started successfully.",
            "call_sid": call_sid
        })

    except Exception as error:

        print("Twilio error:", error)

        update_client(
            client_id,
            status="Call Failed"
        )

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


@twilio_bp.route(
    "/twilio/voice",
    methods=["GET", "POST"]
)
def voice():

    if not validate_twilio_request():
        return "Invalid Twilio signature", 403

    client_id = request.args.get("client_id")
    call_sid = request.values.get("CallSid")

    customer = get_customer(client_id)

    response = VoiceResponse()

    if not customer or not call_sid:
        response.say(
            "Sorry, we cannot access the customer details. Goodbye.",
            language="en-IN"
        )
        response.hangup()
        return str(response)

    call_sessions[call_sid] = {
        "client_id": client_id,
        "name": str(customer.get("name", "there")),
        "phone": str(customer.get("phone", "")),
        "history": [],
        "transcript": [],
        "status": "Calling",
        "follow_up": "",
        "turns": 0,
        "no_input": 0,
        "saved": False
    }

    greeting = (
        f"Hello, am I speaking with {customer.get('name', 'there')}? "
        "I am the automated AI calling assistant of Zenvro Technology. "
        "We help businesses with websites and digital growth. "
        "Is this a convenient time for a short conversation? "
        "You can ask me to stop at any time."
    )

    make_gather(
        response,
        client_id,
        greeting
    )

    return str(response)


@twilio_bp.route(
    "/twilio/respond",
    methods=["POST"]
)
def respond():

    if not validate_twilio_request():
        return "Invalid Twilio signature", 403

    call_sid = request.values.get("CallSid")
    client_id = request.args.get("client_id")

    session = get_session(call_sid)

    response = VoiceResponse()

    if not session:
        response.say(
            "Sorry, this call session has expired. Goodbye.",
            language="en-IN"
        )
        response.hangup()
        return str(response)

    customer_speech = request.values.get(
        "SpeechResult", ""
    ).strip()

    if not customer_speech:

        session["no_input"] += 1

        if session["no_input"] >= 2:
            session["status"] = "No Response"
            response.say(
                "I could not hear your response. Thank you for your time. Goodbye.",
                language="en-IN"
            )
            response.hangup()
            save_call_to_crm(call_sid)
            return str(response)

        make_gather(
            response,
            client_id,
            "Sorry, I could not hear you. Could you please repeat that?"
        )

        return str(response)

    session["no_input"] = 0
    session["turns"] += 1

    session["transcript"].append(
        "Customer: " + customer_speech
    )


    lower_speech = customer_speech.lower()

    opt_out_phrases = [
        "do not call",
        "don't call",
        "stop calling",
        "remove my number",
        "never call me",
        "no more calls"
    ]

    if any(
        phrase in lower_speech
        for phrase in opt_out_phrases
    ):

        session["status"] = "Do Not Call"

        response.say(
            "I understand. We will record your request. "
            "Thank you and goodbye.",
            language="en-IN"
        )

        response.hangup()
        save_call_to_crm(call_sid)

        return str(response)

    session["history"].append({
        "role": "user",
        "content": customer_speech
    })

    try:

        result = generate_agent_response(
            session["history"]
        )

        reply = result["reply"]

        status = result["status"]
        allowed_statuses = [
            "Calling",
            "Interested",
            "Follow-up",
            "Not Interested",
            "Do Not Call",
            "Completed"
        ]

        if status not in allowed_statuses:
            status = "Calling"

        session["status"] = status
        session["follow_up"] = result["follow_up"]

        session["history"].append({
            "role": "assistant",
            "content": reply
        })

        session["transcript"].append(
            "Zenvro AI: " + reply
        )

        should_end = result["end_call"]

        # Keep the initial version's calls short.
        if session["turns"] >= 8:
            should_end = True
            session["status"] = "Completed"

        if should_end:

            response.say(
                reply,
                language="en-IN"
            )

            response.hangup()

            save_call_to_crm(call_sid)

        else:

            make_gather(
                response,
                client_id,
                reply
            )

    except Exception as error:

        print("AI response error:", error)

        session["status"] = "Call Failed"

        response.say(
            "Sorry, I am experiencing a technical issue. "
            "Our team can follow up with you. Goodbye.",
            language="en-IN"
        )

        response.hangup()

        save_call_to_crm(call_sid)

    return str(response)


@twilio_bp.route(
    "/twilio/status",
    methods=["POST"]
)
def call_status():

    if not validate_twilio_request():
        return "Invalid Twilio signature", 403

    call_sid = request.values.get("CallSid")
    call_status = request.values.get("CallStatus", "")

    session = get_session(call_sid)

    if call_status in [
        "busy",
        "no-answer",
        "failed",
        "canceled"
    ]:

        if session:
            session["status"] = (
                "No Answer"
                if call_status == "no-answer"
                else "Call Failed"
            )

            save_call_to_crm(call_sid)

    elif call_status == "completed":

        if session:
            if session["status"] == "Calling":
                session["status"] = "Completed"

            save_call_to_crm(call_sid)

    return "", 204
