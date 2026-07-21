# Security Policy

## Supported Versions

Currently, the following versions of the Zeyang Math Learning System are supported with security updates:

| Version | Supported |
|---------|-----------|
| v1.0.0  | ✅ Yes    |

## Reporting a Vulnerability

If you discover a security vulnerability in the Zeyang Math Learning System, please follow these steps:

### Step 1: Contact Us

Send an email to [security@zeyang-math.com](mailto:security@zeyang-math.com) with the following information:

- Description of the vulnerability
- Steps to reproduce the issue
- Impact assessment (what data/functionality is at risk)
- Any potential mitigation suggestions

### Step 2: Response Time

We will acknowledge receipt of your report within **24 hours** and provide an initial assessment within **48 hours**.

### Step 3: Disclosure Policy

- Vulnerabilities will be fixed as quickly as possible
- A security advisory will be published once the fix is released
- The reporter's name will be credited (with permission)

## Security Best Practices

### API Key Management

- **Never commit API keys** to version control
- API keys are stored securely using Windows Credential Manager
- Default configuration does not include any real API keys
- AI functionality is disabled by default in student mode

### Data Security

- All user data is stored locally in SQLite databases
- No personal data is transmitted to external servers by default
- AI-generated content is validated before being added to the question bank

### Network Security

- Network access is disabled by default
- AI network requests are only made when explicitly enabled by an administrator
- All API requests use HTTPS

## Security Checks

Before each release, the following security checks are performed:

1. **Sensitive Data Scan**: Search for API keys, passwords, and tokens in codebase
2. **Dependency Check**: Verify no vulnerable dependencies
3. **Input Validation**: Ensure all user inputs are properly validated
4. **Access Control**: Confirm admin-only features require authentication

## Responsible Disclosure

We appreciate responsible disclosure of security vulnerabilities. If you follow this policy, we will:

- Not pursue legal action against you
- Credit you in our security advisory
- Thank you for helping keep our users safe