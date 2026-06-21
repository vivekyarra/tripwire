---
name: gitlab_orbit_query
description: Use GitLab Orbit Remote to query the knowledge graph for merge request risk analysis, including changed files, downstream code relationships, historical merge requests, security findings, and reviewer ownership signals.
---

# GitLab Orbit Query Skill

Use GitLab's confirmed pre-built Orbit tools selected on the `tripwire` custom agent:

- `get_graph_schema` (`Orbit: Get Graph Schema`)
- `query_graph` (`Orbit: Query Graph`)

Do not implement a repository-defined REST wrapper for Orbit in Tripwire. The GitLab Duo Agent Platform UI already exposes Orbit as built-in tools for this agent.

## Query Workflow

1. Call `get_graph_schema` before writing graph queries.
2. Use `query_graph` for all graph reads.
3. Keep every query selective with `node_ids`, `filters`, or a narrow `id_range`.
4. Cite exact file paths and symbol names in the final output.

## Useful Entities

- Code: `File`, `Definition`, `ImportedSymbol`, `Directory`, `Branch`
- Merge requests: `MergeRequest`, `MergeRequestDiff`, `MergeRequestDiffFile`
- Security: `Finding`, `SecurityScan`, `Vulnerability`, `VulnerabilityOccurrence`
- Ownership and review history: `User`, `MergeRequest`, `Note`

## Useful Relationships

Use live schema results as the authority. Common documented examples include:

- `AUTHORED`
- `IN_PROJECT`
- `HAS_DIFF`
- `HAS_LATEST_DIFF`
- `HAS_FILE`
- `TRIGGERED`
- `HAS_HEAD_PIPELINE`

## MR Risk Recipes

Use `build_review_merge_request_context` and `list_merge_request_diffs` for MR-local changed files and diff content.

Use `query_graph` for graph traversal:

- Changed files: traverse `MergeRequest` to `MergeRequestDiff` to `MergeRequestDiffFile`.
- Downstream impact: traverse `File` and `Definition` relationships returned by `get_graph_schema`.
- History: traverse prior `MergeRequestDiffFile` nodes for matching `old_path` or `new_path` values.
- Security: connect affected files to `Finding`, `SecurityScan`, `Vulnerability`, and `VulnerabilityOccurrence` nodes when available.

Use `list_security_findings` and `list_vulnerabilities` for GitLab security report context before posting the final MR note.
