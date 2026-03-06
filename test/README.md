# Test Cases — ClaimGuard Insurance Verification Bot

## Structure

```
test/
├── test_cases.json    ← 12 test scenarios with expected outcomes
└── README.md          ← This file
```

## Test Case Fields

| Field | Description |
|-------|-------------|
| `test_id` | Unique test case ID (TC-001 to TC-012) |
| `test_name` | Human-readable scenario description |
| `customer_name` | Name to enter in the form |
| `vehicle_registration_no` | Registration to look up in policy DB |
| `claim_type` | `partial_damage`, `theft`, or `total_loss` |
| `repair_estimate` | Garage repair estimate in ₹ |
| `damage_description` | Text description of the damage |
| `test_image` | Path to the test image (relative to project root) |
| `expected_outcome` | Expected decision, policy details, and reasoning |

## Coverage Matrix

| Test | Scenario | Expected Decision |
|------|----------|-------------------|
| TC-001 | Comprehensive + Zero Dep + Partial | **Approve** |
| TC-002 | Comprehensive + Theft | **Approve** |
| TC-003 | Own Damage + Zero Dep + Hailstorm | **Approve** |
| TC-004 | Third Party + Own Damage keywords | **Reject** |
| TC-005 | Repair > 75% IDV (Constructive Total Loss) | **Escalate** |
| TC-006 | Unregistered vehicle (not in DB) | **Reject** |
| TC-007 | Own Damage + Depreciation (no zero dep) | **Approve** |
| TC-008 | Comprehensive + Total Loss (flood) | **Approve** |
| TC-009 | Third Party + Third Party damage (valid) | **Approve** |
| TC-010 | Old vehicle (2018) + 50% depreciation | **Approve** |
| TC-011 | Premium BMW + Large repair + Zero Dep | **Approve** |
| TC-012 | Description mismatch (house damage on car policy) | **Escalate** |
