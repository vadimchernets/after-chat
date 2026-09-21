# Security

This code starts other AI command-line tools on your computer and ships example agent settings, so safety problems
matter.

## Reporting a vulnerability

Please do not open a public issue. Open a private security advisory instead: repository page, then "Security",
then "Report a vulnerability". Describe what you found, how to reproduce it, and what it lets someone do. You will
get a reply as soon as possible.

## In scope

- A way around a command or tool that the example settings in `safety/` deny.
- A tool or its child processes surviving after `fanout.py`'s time limit, or a credential reaching a tool.
- Text from a tool's answer being followed as an instruction.

Supported version: the latest commit on `main`.
