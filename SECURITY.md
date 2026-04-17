# Security Policy

## Supported Versions

This project is currently maintained on the `main` branch.

## Reporting a Vulnerability

Please do not open public issues for credential leaks, API misuse, or security vulnerabilities.

Instead:

1. Open a private GitHub security advisory if available.
2. If that is not available, contact the maintainer directly through GitHub.

Include:

- affected file or endpoint
- reproduction steps
- severity assessment
- whether credentials or user data may be exposed

## Sensitive Data Rules

- Never commit `config.yaml`.
- Never include real API keys in issues, pull requests, screenshots, or benchmark outputs.
- Generated local data and benchmark outputs should remain outside version control unless they are sanitized examples.
