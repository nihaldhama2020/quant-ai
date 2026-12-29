# Security Policy

## Scope & Current Status
QUANT AI is currently a **local development MVP** (paper trading only, no live customer payments, no real-money exchange orders).

## Reporting a Vulnerability
Please **do not** disclose security vulnerabilities, credential leaks, or exploit details in public GitHub issues.

Report privately to the repository owner using GitHub's **Private Vulnerability Reporting** (once enabled after publishing) or the maintainer's private contact channel listed on their GitHub profile. No formal response SLA is established yet.

Please include:
- Affected component (`frontend`, `backend-java`, or `ai-engine`)
- Steps to reproduce or minimal proof of concept
- Potential impact assessment

## Non-Negotiable Safety Boundaries
- Never commit `.env` files, API keys, JWT secrets, payment secrets, or SQLite `.db` binaries.
- Rotate/revoke any credential immediately if accidentally exposed in Git history.
