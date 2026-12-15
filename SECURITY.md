# Security policy

The development preview targets a single operator on a trusted machine. Fixes go to main. No older release line is maintained.

## Reporting

Use the repository Security tab's private reporting option if available. If it is unavailable, open a public issue titled “Private security contact requested” with no technical details. Wait for a maintainer to arrange a private channel. Never post credentials, private transcripts or sensitive reproduction details in public.

In private, include the affected commit, impact, expected behavior and a minimal synthetic reproduction.

## Deployment boundaries

- Keep the unauthenticated HTTP listener on loopback. Prefer an SSH tunnel for remote clients. Container mode listens on all interfaces inside its Docker network. Review network membership and published ports.
- Only configure backends you control. Backend HTTP traffic is unencrypted. Local network addresses alone establish no trust. Arena sends the prompt to both selected routes.
- The router does not intentionally archive conversations. Client, proxy and inference logs may contain sensitive data. Never put secrets in URLs.
- The handoff CLI stores plaintext notes in .relay/notes.sqlite. Protect this directory and backups with OS permissions. Project labels filter records and provide no user isolation.
- Budget checks are advisory. No payment authorization, spending enforcement or remote ticket actions are implemented.
