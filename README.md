# Tripwire

Tripwire analyzes merge requests with GitLab Orbit's knowledge graph and posts a concrete risk report: downstream impact, historical failure signals, security findings, and suggested reviewers.

## Showcase Finding

In testing, Tripwire caught a silent payment bypass bug where a return-type change (`bool` → `dict`) would make all card validation checks pass regardless of validity, because non-empty dicts are truthy in Python.

The changed file was only `src/validation.py`, but Tripwire identified the real downstream chain:

```text
src/notifications.py
        calls
src/payments.py
        calls
src/validation.py::validate_card()
```

The result was a `CRITICAL` report: invalid cards could be treated as valid, receipts could be sent for invalid transactions, and the affected downstream files were not included in the MR diff.

## Actual Tripwire Output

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

## The Problem

Developers merge code without a precise view of downstream impact. A small file change can affect hidden callers, historically unstable paths, vulnerable code, or review ownership that is not obvious from the diff.

## The Solution

Tripwire queries GitLab Orbit from a GitLab Duo Agent Platform flow. It maps changed files to dependent files and functions, checks prior reverted or hotfixed MRs, counts security findings, and recommends the reviewer most likely to understand the blast radius.

## How It Works

```text
MR mention / assign / assign reviewer
        |
        v
+---------------------+
| fetch_orbit_context |
+---------------------+
        |
        v
+----------------------+
| calculate_risk_score |
+----------------------+
        |
        v
+-----------------+
| post_mr_comment |
+-----------------+
        |
        v
Formatted Tripwire risk report on the MR
```

## Setup

1. Enable GitLab Duo Agent Platform in the GitLab group.
2. Add the Tripwire agent and `mr-risk-analyzer` flow to the project.
3. Enable the flow in the project with `Mention`, `Assign`, and `Assign reviewer` triggers.
4. Assign Tripwire to a merge request, assign it as reviewer, or mention it in a merge request comment.

Tripwire does not auto-fire on MR open or MR update because GitLab custom flow triggers do not expose those event types.

## Invocation

Assign Tripwire as a reviewer on your MR, assign it to the MR, or @-mention it in a comment. It will analyze the merge request using GitLab Orbit's knowledge graph and post a risk report back to the MR.

In this project, Tripwire's flow service account is:

```text
@ai-mr-risk-analyzer-gitlab-ai-hackathon
```

## Built With

- GitLab Orbit
- GitLab Duo Agent Platform
- GitLab Flows
