# Alpaca paper credentials and security

This prototype does not require credentials for reviewing source or running offline tests. Do not put keys in `config.py`, deployment scripts, documentation, chat messages, or GitHub.

**Previous committed credentials must be revoked/rotated in Alpaca.** Removing them at the current GitHub branch does not undo earlier exposure; commit history and clones may retain them.

## Optional paper configuration (PowerShell)

Set the following variables locally using *new paper-only credentials* when investigating the optional broker adapter:

```powershell
$env:ALPACA_API_KEY = '<new paper key>'
$env:ALPACA_API_SECRET = '<new paper secret>'
```

For Bash, use `export ALPACA_API_KEY='...'` and `export ALPACA_API_SECRET='...'` in a private local session. Do not save those commands in version-controlled files.

The repository fixes the credential storage path, not broker compatibility. The optional REST adapter is a legacy prototype and may not work with the installed SDK; absent/unsupported credentials or adapter lead to mock mode. Never use live trading credentials. Review and test in an isolated paper environment before even considering deployment. Docker and AWS scripts are historical examples, not hardened production instructions.

Do not paste credential values in issues or logs. If a credential was ever committed, revoke it rather than relying on deletion.
