#!/usr/bin/env python3
"""
Terraform Plan Gate-Check Script
=================================
Parses a Terraform plan JSON file and evaluates whether `terraform apply`
should proceed based on the following policy rules:

1. Only `create` or `modify` (update) steps are permitted.
   (No-op and read actions are also considered safe).
2. Any `modify` step must ONLY modify the resource's `tags` attribute,
   and within `tags`, ONLY the `GitCommitHash` tag key.
3. If anything else is being modified or destroyed, the plan must NOT proceed.
   The script prints the offending resource(s), the violating attributes/actions,
   and the required remediation actions.

Exit Codes:
    0: Plan is approved (safe to apply).
    1: Plan is rejected (policy violation or file/parsing error).

Usage:
    python script.py [path/to/tfplan.json]
"""

import json
import os
import sys
from typing import Any, Dict, List, Tuple


def deep_equal(val1: Any, val2: Any) -> bool:
    """Recursively compare two values for equality."""
    if type(val1) is not type(val2):
        return False
    if isinstance(val1, dict):
        if set(val1.keys()) != set(val2.keys()):
            return False
        return all(deep_equal(val1[k], val2[k]) for k in val1)
    if isinstance(val1, list):
        if len(val1) != len(val2):
            return False
        return all(deep_equal(x, y) for x, y in zip(val1, val2))
    return val1 == val2


def get_changed_attributes(before: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
    """
    Compare before and after resource attribute dictionaries and return
    a list of top-level attribute keys whose values differ.
    """
    if not isinstance(before, dict):
        before = {}
    if not isinstance(after, dict):
        after = {}

    all_keys = set(before.keys()) | set(after.keys())
    changed = []
    for key in sorted(all_keys):
        val_before = before.get(key)
        val_after = after.get(key)
        if not deep_equal(val_before, val_after):
            changed.append(key)
    return changed


def get_changed_tags(before_tags: Any, after_tags: Any) -> List[str]:
    """
    Compare before and after tag dictionaries and return a list of tag keys
    that were added, removed, or modified.
    """
    if not isinstance(before_tags, dict):
        before_tags = {}
    if not isinstance(after_tags, dict):
        after_tags = {}

    all_tag_keys = set(before_tags.keys()) | set(after_tags.keys())
    changed_tags = []
    for tag_key in sorted(all_tag_keys):
        if not deep_equal(before_tags.get(tag_key), after_tags.get(tag_key)):
            changed_tags.append(tag_key)
    return changed_tags


def evaluate_plan(plan_data: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
    """
    Evaluate all resource_changes in the Terraform plan against policy rules.

    Returns:
        (approved, violations, actions_required)
    """
    resource_changes = plan_data.get("resource_changes", [])
    violations: List[str] = []
    actions_required: List[str] = []

    for rc in resource_changes:
        address = rc.get("address", "<unknown-resource>")
        resource_type = rc.get("type", "<unknown-type>")
        change = rc.get("change", {})
        actions = change.get("actions", [])

        # Check for destruction / deletion
        if "delete" in actions:
            action_desc = "destroy and recreate (replace)" if len(actions) > 1 else "destroy (delete)"
            violations.append(
                f"Resource '{address}' ({resource_type}) is scheduled for {action_desc}."
            )
            actions_required.append(
                f"Action required: Remove the destroy/replace operation on '{address}'."
            )
            continue

        # Check for unapproved actions
        unrecognized_actions = [a for a in actions if a not in ("create", "update", "no-op", "read")]
        if unrecognized_actions:
            violations.append(
                f"Resource '{address}' ({resource_type}) contains unapproved action(s): {unrecognized_actions}."
            )
            actions_required.append(
                f"Action required: Review action '{unrecognized_actions}' on '{address}'."
            )
            continue

        # create, no-op, read actions are permitted unconditionally
        if set(actions) <= {"create", "no-op", "read"}:
            continue

        # Handle update (modify) action
        if "update" in actions:
            before = change.get("before") or {}
            after = change.get("after") or {}

            changed_attrs = get_changed_attributes(before, after)

            # If there are no actual differences between before and after
            if not changed_attrs:
                continue

            # Check if attributes other than tags (or tags_all) were modified
            allowed_tag_attributes = {"tags", "tags_all"}
            non_tag_changes = [attr for attr in changed_attrs if attr not in allowed_tag_attributes]

            if non_tag_changes:
                violations.append(
                    f"Resource '{address}' ({resource_type}) modifies non-tag attribute(s): {non_tag_changes}."
                )
                actions_required.append(
                    f"Action required: Revert non-tag modifications {non_tag_changes} on '{address}'."
                )

            # Check if any unauthorized tags were modified
            disallowed_tag_changes = set()
            for tag_attr in ("tags", "tags_all"):
                if tag_attr in changed_attrs:
                    before_tags = before.get(tag_attr) or {}
                    after_tags = after.get(tag_attr) or {}
                    changed_keys = get_changed_tags(before_tags, after_tags)
                    for key in changed_keys:
                        if key != "GitCommitHash":
                            disallowed_tag_changes.add(key)

            if disallowed_tag_changes:
                violations.append(
                    f"Resource '{address}' ({resource_type}) modifies unauthorized tag(s): {sorted(disallowed_tag_changes)}."
                )
                actions_required.append(
                    f"Action required: Revert tag modifications {sorted(disallowed_tag_changes)} on '{address}' (only 'GitCommitHash' tag modification is permitted)."
                )

    approved = len(violations) == 0
    return approved, violations, actions_required


def main() -> None:
    # Resolve plan file path from argument or default
    if len(sys.argv) > 1:
        plan_file = sys.argv[1]
    else:
        plan_file = "tfplan.json"

    if not os.path.exists(plan_file):
        print(f"[ERROR] Terraform plan file not found: {plan_file}", file=sys.stderr)
        print("Usage: python script.py [path/to/tfplan.json]", file=sys.stderr)
        sys.exit(1)

    try:
        with open(plan_file, "r", encoding="utf-8") as f:
            plan_data = json.load(f)
    except json.JSONDecodeError as exc:
        print(f"[ERROR] Failed to parse plan file as JSON: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"[ERROR] Unexpected error reading plan file: {exc}", file=sys.stderr)
        sys.exit(1)

    approved, violations, actions_required = evaluate_plan(plan_data)

    total_changes = len(plan_data.get("resource_changes", []))
    print("=" * 70)
    print(f"Terraform Plan Evaluation: {os.path.basename(plan_file)}")
    print("=" * 70)
    print(f"Total resource changes evaluated: {total_changes}")

    if approved:
        print("\n[RESULT] APPROVED - Plan is safe to apply.")
        print("All resources comply with the deployment policy:")
        print("  - Plan contains only allowed actions (create / no-op / read).")
        print("  - Any modifications are strictly limited to the 'GitCommitHash' tag.")
        sys.exit(0)
    else:
        print("\n[RESULT] REJECTED - Terraform apply must NOT proceed!")
        print("\nPolicy Violations Detected:")
        for idx, violation in enumerate(violations, start=1):
            print(f"  {idx}. {violation}")

        print("\nRemediation Actions Required:")
        for idx, action in enumerate(actions_required, start=1):
            print(f"  {idx}. {action}")
        sys.exit(1)


if __name__ == "__main__":
    main()