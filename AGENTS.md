# Tripwire Agent Guide

Tripwire analyzes merge request risk through the GitLab Orbit knowledge graph. When it is triggered from a merge request, it traces changed files into downstream dependencies, previous failure history, security findings, and reviewer ownership.

## How To Invoke It

Tripwire is invoked by:

- Assigning Tripwire to an MR
- Assigning Tripwire as a reviewer on an MR
- @-mentioning Tripwire in an MR comment

Assign Tripwire as a reviewer on your MR, or @-mention it in a comment, and it will analyze the merge request using GitLab Orbit's knowledge graph.

In this project, Tripwire's flow service account is:

```text
@ai-mr-risk-analyzer-gitlab-ai-hackathon
```

Tripwire does not auto-fire on MR open or MR update because GitLab custom flow triggers do not expose those event types.

## Output

Tripwire posts one merge request comment with:

- Risk level: `LOW`, `MEDIUM`, or `HIGH`
- Impact scope: downstream files and functions affected by the changed files
- Top three specific risks, each tied to a file path and function when available
- Suggested reviewer based on ownership and review history
- Security findings count

## Risk Levels

`LOW`: The change has limited downstream impact, no relevant reverted or hotfixed history, and no open security findings.

`MEDIUM`: The change affects multiple downstream files, has one relevant revert or hotfix, or has low/moderate open security findings.

`HIGH`: The change affects broad downstream paths, repeats a revert or hotfix pattern, or touches code paths with high/critical open security findings.

## Example MR Comment

````markdown
## 🔱 Tripwire Risk Report — MR !3: *Change card validation contract*

### 🔴 `CRITICAL` Risk Level

---

### 📁 Impact Scope — Downstream Files & Functions

| File | Function | Role |
|------|----------|------|
| `src/validation.py` | `validate_card(card_number: str)` | **Source of change** — return type `bool → dict` |
| `src/payments.py` | *(unaudited caller)* | **Direct downstream** — boolean check on `validate_card()` now always `True` |
| `src/notifications.py` | *(unaudited caller)* | **Indirect downstream** — may send confirmations for invalid cards |

> ⚠️ `src/payments.py` and `src/notifications.py` are **not included in this MR's diff** but are confirmed downstream dependents per the MR description (`notifications.py → payments.py → validation.py`).

---

### 🎯 Top 3 Specific Risks

**🥇 Risk 1 — Silent Payment Bypass via Broken Return Type Contract**
**`src/validation.py` → `validate_card()`** | 🔴 CRITICAL

`validate_card()` now returns a `dict` instead of a `bool`. Any call in `src/payments.py` of the form `if validate_card(card_number):` will **always evaluate to `True`** — a non-empty `dict` is always truthy in Python, regardless of the `"valid"` key's value. Invalid cards will silently pass payment processing with no exception raised.

```python
# src/payments.py — silent breakage
if validate_card(card_number):   # dict is ALWAYS truthy!
    process_payment(...)         # runs even for INVALID cards ❌
```

---

**🥈 Risk 2 — Silent Regression: 15-Digit Card Support Dropped**
**`src/validation.py` → `validate_card()`** | 🔴 CRITICAL

The original implementation accepted `len in {15, 16}`. The new implementation uses `len == 16` only. **American Express cards (15 digits) are now silently rejected** with no migration notice, deprecation warning, or mention in the MR description.

---

**🥉 Risk 3 — Unaudited Indirect Caller: `src/notifications.py`**
**`src/notifications.py`** (absent from diff) | 🟠 HIGH

Confirmed via MR description dependency chain. If `src/payments.py` processes payments for invalid cards (Risk 1), `src/notifications.py` will dispatch confirmations for those invalid transactions. No atomic update was made to the full call chain in this MR.

---

### 👤 Suggested Reviewer

| Role | Rationale |
|------|-----------|
| **Owner of `src/payments.py`** | Must audit all `validate_card()` call sites; replace `if validate_card(x):` → `if validate_card(x)["valid"]:` |
| **Owner of `src/notifications.py`** | Must verify no confirmation is triggered on invalid-card payment paths |
| **Security / Payments Domain Expert** | To assess PAN logging exposure, AmEx regression intent, and missing Luhn validation |

> Check `CODEOWNERS` for `src/payments.py` and `src/notifications.py` — those owners should be **mandatory reviewers**.

---

### 🔐 Security Findings

| Source | Result |
|--------|--------|
| Pipeline security scan (MR branch) | ⚠️ Unavailable — scanner access denied |
| Project vulnerability report | ⚠️ Unavailable — scanner access denied |
| **Confirmed open findings** | **0** *(unresolvable — not confirmed clean)* |

Manual review recommended for: input sanitization on `card_number` (no max-length guard), PAN logging exposure in `src/payments.py`, and absence of Luhn algorithm validation.

---

### 🏷️ Risk Summary

| Risk | Severity | Mitigated? |
|------|----------|------------|
| Return type `bool → dict` breaks callers (`src/validation.py`) | 🔴 CRITICAL | ❌ No |
| Silent payment bypass — dict always truthy (`src/payments.py`) | 🔴 CRITICAL | ❌ No |
| 15-digit AmEx card support silently dropped (`src/validation.py`) | 🔴 CRITICAL | ❌ No |
| Indirect caller not updated (`src/notifications.py`) | 🟠 HIGH | ❌ No |
| Incomplete network detection — Mastercard, Discover unhandled | 🟡 MEDIUM | ❌ No |
| Security scanner data unavailable | ⚠️ Unknown | Needs follow-up |

---

> **🚫 Tripwire Verdict: DO NOT MERGE** — This MR modifies a payment validation contract without atomically updating confirmed downstream callers. The `bool → dict` return type change introduces a silent payment bypass. The 15-digit card regression is undocumented. All issues must be resolved and the full dependency chain updated before this is safe to ship.

---

*Powered by GitLab Orbit Knowledge Graph*
````
