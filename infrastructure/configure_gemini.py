# FogRoute AI
"""Run locally on the deployment computer. Never pass the key on the command line."""
import tkinter as tk
from tkinter import simpledialog
import boto3
from botocore.exceptions import ClientError


def main():
    session = boto3.Session(profile_name="fogroute", region_name="ap-southeast-2")
    ssm = session.client("ssm")
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    value = simpledialog.askstring("FogRoute | AWS Sydney",
        "Paste the free-tier Gemini API key for FogRoute.\n"
        "OK saves it encrypted in AWS Parameter Store at /fogroute/demo/gemini-key.\n"
        "Only use a project with billing disabled.", show="*", parent=root)
    root.destroy()
    if not value or not value.strip():
        raise SystemExit("Cancelled. No key saved.")
    try:
        ssm.put_parameter(Name="/fogroute/demo/gemini-key", Type="SecureString",
                          Value=value.strip(), Tier="Standard", Overwrite=False)
    except ClientError as exc:
        raise SystemExit(exc.response["Error"]["Code"]) from None
    except Exception as exc:
        raise SystemExit(type(exc).__name__) from None
    print("Encrypted parameter created.")


if __name__ == "__main__":
    main()
