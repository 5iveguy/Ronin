import argparse
import sys

from core.main import run_pipeline
from leads import run as run_leads


# ---------------- SCAN ----------------
def scan_command(file_path):
    try:
        result = run_pipeline(file_path)

        print("\n--- RONIN SCAN RESULT ---")
        print("File:   ", result.file_path)
        print("Score:  ", result.trust_score)
        print("Level:  ", result.trust_level)
        print("Action: ", result.policy_action)
        print("Reason: ", result.policy_reason)
        print("--------------------------\n")

    except Exception as e:
        print(f"[ERROR] Scan failed: {e}")
        sys.exit(1)


# ---------------- LEADS ----------------
def leads_command(industry, cities):
    city_list = [c.strip() for c in cities.split(",")]
    run_leads(industry, city_list)


# ---------------- MAIN CLI ----------------
def main():

    parser = argparse.ArgumentParser(
        description="Ronin Security Engine"
    )

    subparsers = parser.add_subparsers(dest="command")

    # ---------- SCAN ----------
    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan a file"
    )
    scan_parser.add_argument(
        "file",
        help="Path to file"
    )

    # ---------- LEADS ----------
    leads_parser = subparsers.add_parser(
        "leads",
        help="Collect business leads"
    )

    leads_parser.add_argument(
        "--industry",
        required=True,
        help="Industry type (ex: welding)"
    )

    leads_parser.add_argument(
        "--cities",
        required=True,
        help="Comma separated cities"
    )

    args = parser.parse_args()

    if args.command == "scan":
        scan_command(args.file)

    elif args.command == "leads":
        leads_command(args.industry, args.cities)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
