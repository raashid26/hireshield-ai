"""End-to-end live verification script for the deployed HireShield Gradio Space."""

from __future__ import annotations

import argparse
import json
import os
import sys
from getpass import getpass

from gradio_client import Client

SAMPLE_SCAM = (
    "Congratulations! You have been hired for a Remote Data Entry Specialist role at "
    "Apex Global Logistics ($48/hr, no interview required). Message Hiring Manager "
    "David Miller on Telegram (@david_apex_hr) within 2 hours and confirm your address "
    "so we can mail a $2,850 check for your MacBook Pro from our approved vendor."
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify HireShield Gradio Space inference.")
    parser.add_argument(
        "--space-id",
        default="vidurvarshan-07/hireshield-fraud-detector",
        help="Target Hugging Face Space ID or local Gradio URL (e.g. http://127.0.0.1:7860).",
    )
    parser.add_argument("--timeout", type=int, default=600, help="HTTP timeout in seconds.")
    parser.add_argument("--username", help="Gradio username. The password is prompted securely.")
    parser.add_argument("--max-new-tokens", type=int, default=768)
    args = parser.parse_args()

    token = os.environ.get("HF_TOKEN")
    if not token and not args.space_id.startswith("http"):
        print("Warning: HF_TOKEN is not set; private Spaces require a valid token.", file=sys.stderr)

    is_url = args.space_id.startswith(("http://", "https://"))
    auth = (args.username, getpass("Gradio password: ")) if args.username else None
    client = Client(args.space_id, token=None if is_url or auth else token, auth=auth,
                    httpx_kwargs={"timeout": args.timeout})
    print("=== API Schema ===")
    print(client.view_api(return_format="str"))

    print("=== Running live inference ===")
    result = client.predict(
        recruitment_text=SAMPLE_SCAM,
        context_type="Offer Letter / Onboarding",
        additional_metadata="Sender: apex-careers-team@gmail.com",
        max_new_tokens=args.max_new_tokens,
        temperature=0.2,
        api_name="/analyze_recruitment_fraud",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))

    if not isinstance(result, dict):
        print("FAIL: Expected dict response from /analyze_recruitment_fraud.", file=sys.stderr)
        return 1

    required_keys = {
        "status",
        "risk_level",
        "assessment_summary",
        "red_flags",
        "supporting_evidence",
        "recommended_actions",
    }
    missing = required_keys - set(result.keys())
    if missing:
        print(f"FAIL: Missing keys in response: {sorted(missing)}", file=sys.stderr)
        return 1

    if result.get("status") != "ok":
        print(f"FAIL: Endpoint returned error status: {result.get('error')}", file=sys.stderr)
        return 1

    valid_levels = {"LOW", "MEDIUM", "HIGH", "CRITICAL", "INSUFFICIENT_INFORMATION"}
    if result.get("risk_level") not in valid_levels:
        print(f"FAIL: Unexpected risk_level for status=ok: {result.get('risk_level')}", file=sys.stderr)
        return 1

    print("PASS: Live inference returned valid structured HireShield JSON.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
