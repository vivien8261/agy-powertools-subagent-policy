#!/usr/bin/env python3
"""PreToolUse hook enforcing Powertools MCP subagent delegation policy.

Blocks native `define_subagent` unconditionally and blocks native `invoke_subagent`
for every `TypeName` except the explicitly exempted `browser` and `image-generator`.
"""

import json
import sys

EXEMPT_TYPES = {"browser", "image-generator"}


def parse_args(raw):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            return {}
    return raw if isinstance(raw, dict) else {}


def emit(decision, reason=None):
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")


def main():
    raw_input = sys.stdin.read()
    try:
        payload = json.loads(raw_input) if raw_input.strip() else {}
    except Exception:
        emit("allow")
        return

    if not isinstance(payload, dict):
        emit("allow")
        return

    call = payload.get("toolCall") or payload.get("tool_call") or payload
    if not isinstance(call, dict):
        emit("allow")
        return

    tool_name = str(
        call.get("name") or call.get("toolName") or call.get("tool_name") or ""
    ).strip()

    if tool_name == "define_subagent":
        emit(
            "deny",
            "Subagent Delegation Policy: Creating native subagents via define_subagent "
            "is prohibited. Delegate using Powertools MCP (agy-powertools_external: "
            "external_worker_run / external_ask) instead.",
        )
        return

    if tool_name == "invoke_subagent":
        args = parse_args(
            call.get("args")
            or call.get("arguments")
            or call.get("toolInput")
            or call.get("tool_input")
        )
        type_name = str(
            args.get("TypeName")
            or args.get("typeName")
            or args.get("type_name")
            or ""
        ).strip()

        if type_name.lower() in EXEMPT_TYPES:
            emit("allow")
            return

        emit(
            "deny",
            f"Subagent Delegation Policy: Native invoke_subagent (TypeName={type_name!r}) "
            "is prohibited. Only 'browser' and 'image-generator' are exempted. "
            "Delegate using Powertools MCP (agy-powertools_external: "
            "external_worker_run / external_ask) instead.",
        )
        return

    emit("allow")


if __name__ == "__main__":
    main()
