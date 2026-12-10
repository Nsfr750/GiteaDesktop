# Security Policy

## Supported Versions

Security updates are provided for the latest released version of
Gitea Desktop.

| Version | Supported          |
| ------- | ------------------ |
| 1.1.x   | :white_check_mark: |
| ≤ 1.0.x | :x:                |

## Reporting a Vulnerability

If you discover a security vulnerability in this project, please report it
responsibly:

- **Email:** [info@tuxxle.org](mailto:info@tuxxle.org)
- **GitHub:** open a private security advisory on
  [github.com/Nsfr750](https://github.com/Nsfr750)

Please **do not** open a public issue for security vulnerabilities.

When reporting, please include:

- A description of the vulnerability
- Steps to reproduce the issue
- The affected version(s)
- Any potential impact

You should receive an acknowledgement within a few days. We will work with
you to understand and resolve the issue before any public disclosure.

## Scope

This application runs `git` commands on local repositories and talks to a
user-configured Gitea server over HTTPS. It stores the access token in the
OS credential manager (via `keyring`) when available, otherwise in
`QSettings`, and offers an option to disable SSL verification for
self-signed certificates.

Reports about token/credential leakage, command injection through crafted
repository paths or branch names, unsafe handling of remote URLs, and
issues that could send credentials to a host other than the configured
server are especially welcome.
