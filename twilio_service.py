import os
from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

account_sid = os.getenv("TWILIO_ACCOUNT_SID")
auth_token = os.getenv("TWILIO_AUTH_TOKEN")
from_number = os.getenv("TWILIO_PHONE_NUMBER")
public_url = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")

twilio_client = Client(account_sid, auth_token)


def make_call(customer_number, client_id):

    if not public_url.startswith("https://"):
        raise ValueError("PUBLIC_BASE_URL must be a public HTTPS URL.")

    call = twilio_client.calls.create(
        to=customer_number,
        from_=from_number,

        url=(
            f"{public_url}/twilio/voice"
            f"?client_id={client_id}"
        ),

        method="POST",

        status_callback=(
            f"{public_url}/twilio/status"
            f"?client_id={client_id}"
        ),

        status_callback_method="POST",

        status_callback_event=[
            "initiated",
            "ringing",
            "answered",
            "completed"
        ],

        time_limit=180
    )

    return call.sid
print(
    "Twilio Account SID loaded:",
    bool(account_sid)
)

print(
    "Twilio Auth Token loaded:",
    bool(auth_token)
)

print(
    "Twilio Phone Number loaded:",
    bool(from_number)
)