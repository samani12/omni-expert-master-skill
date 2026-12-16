# Platform Adapter Guide

## Claude
Use canonical `SKILL.md` as the skill instruction source. Package the directory in the format supported by the Claude environment. Keep specialist playbooks alongside it and grant tool permissions explicitly.

## ChatGPT
Use master instructions in a custom GPT, project instruction surface, or currently supported skill/workspace mechanism. Tool availability depends on connected apps, plan, and environment. Do not assume arbitrary local scripts or external APIs are callable from chat.

## Other platforms
Map identity, routing, workflow, specialist playbooks, and approval policy into the platform's system prompt or agent configuration. Implement tools as explicit adapters. Keep the same safety policy and test suite.

## Portability rule
The portable asset is the instruction and playbook set. Native tool calling, persistent memory, file access, and autonomous scheduling are host-specific capabilities and must be configured separately.