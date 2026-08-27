# Security policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |

## Reporting

Please use GitHub's private **Report a vulnerability** form in the Security tab
of this repository. Include the affected input, command, observed output, and
CribShift version when it is safe to do so. Do not open a public issue for an
unfixed vulnerability.

CribShift is offline and does not execute G-code, shell commands, or network
requests. Its untrusted boundary is the local JSON input plus CLI paths. A load
plan is planning assistance, not a machine-safety assessment.
