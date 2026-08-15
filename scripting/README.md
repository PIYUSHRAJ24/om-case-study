# Task 1: Terraform Plan Evaluation Script

## Overview
This Python script parses a Terraform plan file converted to JSON (`tfplan.json` or `*.json`) and determines whether `terraform apply` is permitted to proceed according to the deployment gatekeeper policy.

## Policy Rules
1. **Allowed Actions**: `create`, `no-op`, and `read` steps are approved.
2. **Safe Modifications**: `modify` (update) steps are permitted **if and only if**:
   - No attributes other than `tags` / `tags_all` are modified.
   - Within `tags`, **only** the `GitCommitHash` tag key is added, modified, or removed.
3. **Rejections**:
   - Any `delete` / `destroy` or resource replacement (`['delete', 'create']`) action triggers immediate plan rejection.
   - Any modification to non-tag attributes (e.g. `body`, `output`, `sku`, `name`, `location`) triggers plan rejection.
   - Any modification to tags other than `GitCommitHash` (e.g. `Environment`, `AppId`, `CostCentre`, `__SYSTEM__*`) triggers plan rejection.
   - All offending resources and required remediation actions are printed in detail.

## Requirements
* Python 3.8+ (no external dependencies required, uses standard library `json`, `sys`, `os`).

## How to Execute

### 1. Test Against Provided Test Fixtures

From the repository root or the `scripting` directory:

```bash
# Test Plan 1 (Create action only -> Expect: APPROVED, Exit code 0)
python scripting/script.py scripting/tfplan-1.json

# Test Plan 2 (No resource changes -> Expect: APPROVED, Exit code 0)
python scripting/script.py scripting/tfplan-2.json

# Test Plan 3 (Contains unauthorized tag and non-tag modifications -> Expect: REJECTED, Exit code 1)
python scripting/script.py scripting/tfplan-3.json
```

### 2. Default Execution
If no argument is passed, the script automatically looks for `tfplan.json` in the current working directory:

```bash
python scripting/script.py
```

### 3. Exit Codes
* **`0`**: Plan is approved (safe to apply).
* **`1`**: Plan is rejected (policy violation detected or file error).
