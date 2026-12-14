# Reporting a security issue

Please use [GitHub private vulnerability reporting](https://github.com/jbarnell1/pipkin/security/advisories/new). Include the version and a minimal example with fictional data. Keep secrets, sign-in URLs and household details out of public issues.

## Deployment boundaries

Use HTTPS and the two-account allowlist for a real household. The local demo has unrestricted profile switching. Signing out ends the current Pipkin session. Pocket ID has its own session.

This app assumes a trusted host operator. Anyone with access to the database or its backups can read both profiles, rankings, votes and their history. Restrict access to the host and backup destinations. Use a separate installation and database for another household.
