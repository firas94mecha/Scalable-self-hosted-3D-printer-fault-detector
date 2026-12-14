# Security policy

## Supported versions

The project intends to provide best-effort security maintenance for the latest stable Community Edition release, beginning with v1.0.0 once published. Historical development commits, superseded releases and unsupported configurations are not guaranteed security fixes. There is no long-term support schedule or guaranteed patch availability. Users should update to a current stable release when available and follow the documented deployment requirements.

## Reporting a vulnerability privately

Do not disclose exploitable vulnerabilities in public issues, discussions, pull requests or commit messages.

The planned reporting channel is GitHub private vulnerability reporting. It will be enabled as part of the public release process. Once available, open the repository's **Security and quality** tab and select **Report a vulnerability** (on the security advisories page), or use the following private reporting form:

https://github.com/firas94mecha/Scalable-self-hosted-3D-printer-fault-detector/security/advisories/new

If the option is not available, authorized collaborators should use an existing private communication channel with the maintainer. If no such channel exists and public issues are available, open an issue asking only for a private security contact method. Do not include vulnerability details, proof-of-concept material or affected deployment information in that issue. No public security email address is designated by this policy.

A useful private report includes:

- Affected release or commit and relevant environment.
- A description of the vulnerability and prerequisites.
- Minimal reproduction steps using an authorized test environment.
- Potential impact and affected components.
- Suggested mitigation, if known.

Use synthetic or redacted examples. Never include actual passwords, tokens, private configuration, unnecessary personal information or third-party deployment information. Do not test systems without authorization. Coordinate any public disclosure with the maintainer to allow time for investigation and mitigation.

## Response expectations

The project is independently maintained. Reports are reviewed on a best-effort basis. The maintainer may request more information, assess impact, develop mitigations or publish an advisory when appropriate. Response times, resolution deadlines, continuous monitoring and patches are not guaranteed. This policy does not provide commercial support or authorize testing of systems you do not own or have permission to assess.

## Deployment limitations

Read the [README operational boundaries](README.md#operational-boundaries), [installation guide](docs/installation.md), [configuration guide](docs/m13-user-guide.md) and [device provisioning and authentication guide](docs/esp32_cam_provisioning_and_authentication.md). The management interface is bound to localhost. ESP32 HTTP traffic is authenticated but not encrypted; use a trusted isolated network. HTTP transport does not itself provide encryption or transport integrity. Follow the documented network isolation recommendations and do not expose services or monitoring devices directly to untrusted networks. Protect administrator credentials, device authentication material, Telegram bot tokens and private runtime configuration; preserve authentication and CSRF controls. Review security implications of deployment changes before using the system.

The fault detector is not a certified or safety-rated machine protection system and must not replace independent safety mechanisms, safe operating practices or appropriate supervision.
