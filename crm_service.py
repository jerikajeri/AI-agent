import os
import pandas as pd


CRM_FILE = "crm/clients.csv"


def get_clients():

    if not os.path.exists(CRM_FILE):
        return pd.DataFrame()

    try:
        return pd.read_csv(
            CRM_FILE,
            dtype={"phone": str}
        )
 
    except Exception as error:
        print("CRM read error:", error)
        return pd.DataFrame()


def update_client(
    client_id,
    requirement=None,
    proposal_sent=None,
    form_sent=None,
    status=None,
    follow_up=None
):

    df = get_clients()

    if df.empty:
        print("CRM is empty.")
        return False

    df["id"] = df["id"].astype(str)

    match = df["id"] == str(client_id)

    if not match.any():
        print("Client ID not found:", client_id)
        return False

    if requirement is not None:
        df.loc[match, "requirement"] = requirement

    if proposal_sent is not None:
        df.loc[match, "proposal_sent"] = proposal_sent

    if form_sent is not None:
        df.loc[match, "form_sent"] = form_sent

    if status is not None:
        df.loc[match, "status"] = status

    if follow_up is not None:
        df.loc[match, "follow_up"] = follow_up

    try:

        df.to_csv(
            CRM_FILE,
            index=False
        )

        return True

    except Exception as error:

        print("CRM update error:", error)
        return False