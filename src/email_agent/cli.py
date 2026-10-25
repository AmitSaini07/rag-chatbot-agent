"""
Command line:
  uv run email-agent --sop sample_data/sop.md --client sample_data/client.md
"""
import argparse
import logging

from email_agent.document_loader import load_file
from email_agent.service import generate_email


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a personalized email for a client.")
    parser.add_argument("--sop", required=True, help="Path to SOP document")
    parser.add_argument("--client", required=True, help="Path to client data document")
    parser.add_argument("--provider", choices=["openai", "gemini"], default=None)
    parser.add_argument("--json", action="store_true", help="Print full result as JSON")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    result = generate_email(load_file(args.sop), load_file(args.client), args.provider)

    if args.json:
        print(result.model_dump_json(indent=2))
        return
    print("\n" + "=" * 60 + "\n" + result.email_text + "\n" + "=" * 60)
    status = "PASSED" if result.validation.passed else "FAILED"
    print(f"SOP check: {status}  (rewrites: {result.rewrite_attempts})")
    for issue in result.validation.issues:
        print(f"  - {issue}")


if __name__ == "__main__":
    main()
