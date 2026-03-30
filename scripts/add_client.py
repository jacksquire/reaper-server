#!/usr/bin/env python3
"""
Add a new client/brand to The Reaper system.

Usage:
    python scripts/add_client.py
    # Interactive mode

Or:
    python scripts/add_client.py --client-id your-brand --name "Your Brand" --industry "Your Industry" --revenue 50000
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import get_db_session
from reaper.models import Client


def interactive_add():
    """Interactively add a new client."""
    print("\n" + "=" * 60)
    print("  The Reaper - Add New Client")
    print("=" * 60 + "\n")

    # Get client ID
    client_id = input("Enter client ID (lowercase, kebab-case, e.g., 'acme-corp'): ").strip()
    if not client_id or not client_id.replace("-", "").isalnum():
        print("❌ Invalid client ID format")
        return

    # Get client name
    name = input("Enter client name (e.g., 'ACME Corporation'): ").strip()
    if not name:
        print("❌ Client name required")
        return

    # Get industry
    industry = input("Enter industry (e.g., 'B2B SaaS', 'Agency', 'E-commerce'): ").strip()
    if not industry:
        print("❌ Industry required")
        return

    # Get monthly revenue
    while True:
        try:
            revenue_str = input("Enter monthly revenue ($): ").strip()
            monthly_revenue = int(revenue_str.replace(",", "").replace("$", ""))
            break
        except ValueError:
            print("❌ Please enter a valid number")

    # Get risk tolerance
    print("\nRisk Tolerance:")
    print("  1. Low")
    print("  2. Medium")
    print("  3. High")
    print("  4. Very High")
    risk_choice = input("Select (1-4, default 2): ").strip() or "2"
    risk_map = {"1": "low", "2": "medium", "3": "high", "4": "very_high"}
    risk_tolerance = risk_map.get(risk_choice, "medium")

    # Get strategic goals
    print("\nStrategic Goals (enter one per line, blank line to finish):")
    goals = []
    while len(goals) < 5:
        goal = input(f"Goal {len(goals) + 1}: ").strip()
        if not goal:
            break
        goals.append(goal)

    if not goals:
        print("⚠️  No strategic goals entered")
        goals = []

    # Confirm
    print("\n" + "=" * 60)
    print("  Confirm New Client")
    print("=" * 60)
    print(f"Client ID:        {client_id}")
    print(f"Name:             {name}")
    print(f"Industry:         {industry}")
    print(f"Monthly Revenue:  ${monthly_revenue:,}")
    print(f"Risk Tolerance:   {risk_tolerance}")
    print(f"Strategic Goals:  {len(goals)}")
    for i, goal in enumerate(goals, 1):
        print(f"  {i}. {goal}")
    print("=" * 60 + "\n")

    confirm = input("Create this client? (yes/no): ").strip().lower()
    if confirm not in ("yes", "y"):
        print("❌ Cancelled")
        return

    # Create client
    add_client_to_db(
        client_id=client_id,
        name=name,
        industry=industry,
        monthly_revenue=monthly_revenue,
        risk_tolerance=risk_tolerance,
        strategic_goals=goals,
    )


def add_client_to_db(
    client_id: str,
    name: str,
    industry: str,
    monthly_revenue: int,
    risk_tolerance: str = "medium",
    strategic_goals: list[str] | None = None,
):
    """Add a client to the database."""
    try:
        with get_db_session() as db:
            # Check if client already exists
            existing = db.query(Client).filter(Client.id == client_id).first()
            if existing:
                print(f"❌ Client '{client_id}' already exists")
                return False

            # Create new client
            client = Client(
                id=client_id,
                name=name,
                industry=industry,
                monthly_revenue=monthly_revenue,
                risk_tolerance=risk_tolerance,
                strategic_goals=strategic_goals or [],
                is_active=True,
                created_at=datetime.utcnow(),
            )

            db.add(client)
            db.commit()

            print("\n✅ Client created successfully!\n")
            print(f"Client ID:        {client.id}")
            print(f"Name:             {client.name}")
            print(f"Industry:         {client.industry}")
            print(f"Monthly Revenue:  ${client.monthly_revenue:,}")
            print(f"Risk Tolerance:   {client.risk_tolerance}")
            print(f"Strategic Goals:  {len(client.strategic_goals)}")
            print(f"Created:          {client.created_at}")
            print(f"Is Active:        {client.is_active}")
            print("\nNext steps:")
            print(f"1. Add data sources: python scripts/add_data_source.py {client.id}")
            print(f"2. Add API credentials to .env for {client.id}")
            print(f"3. Verify: curl http://localhost:8000/api/clients/{client.id}")
            print()

            return True

    except Exception as e:
        print(f"❌ Error creating client: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Add a new client/brand to The Reaper system"
    )
    parser.add_argument("--client-id", help="Client ID (kebab-case)")
    parser.add_argument("--name", help="Client name")
    parser.add_argument("--industry", help="Industry")
    parser.add_argument("--revenue", type=int, help="Monthly revenue")
    parser.add_argument(
        "--risk",
        default="medium",
        choices=["low", "medium", "high", "very_high"],
        help="Risk tolerance",
    )
    parser.add_argument("--goals", help="Strategic goals (JSON array or comma-separated)")

    args = parser.parse_args()

    # If all arguments provided, use them directly
    if args.client_id and args.name and args.industry and args.revenue:
        # Parse goals
        goals = []
        if args.goals:
            try:
                goals = json.loads(args.goals)
            except json.JSONDecodeError:
                goals = [g.strip() for g in args.goals.split(",")]

        add_client_to_db(
            client_id=args.client_id,
            name=args.name,
            industry=args.industry,
            monthly_revenue=args.revenue,
            risk_tolerance=args.risk,
            strategic_goals=goals,
        )
    else:
        # Use interactive mode
        interactive_add()


if __name__ == "__main__":
    main()
