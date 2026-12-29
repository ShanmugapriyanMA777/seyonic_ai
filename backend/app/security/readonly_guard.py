"""Strict Read-Only tool registry preventing any write, mutate, deploy, restart, or rollback tools."""

from dataclasses import dataclass
from typing import Any, Callable


class ExecutionProhibitedError(PermissionError):
    """Raised whenever any component attempts to register or call a non-read-only tool."""


FORBIDDEN_CAPABILITY_KEYWORDS = (
    "write",
    "execute",
    "exec",
    "mutate",
    "modify",
    "update",
    "delete",
    "drop",
    "insert",
    "restart",
    "deploy",
    "rollback",
    "apply",
    "patch",
    "remediate",
    "shell",
    "subprocess",
)


@dataclass(frozen=True)
class RegisteredReadOnlyTool:
    name: str
    description: str
    access_mode: str
    handler: Callable[..., Any]


class ReadOnlyToolRegistry:
    """Registry that structurally rejects any write/execution capability."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredReadOnlyTool] = {}

    def register(self, name: str, description: str, access_mode: str, handler: Callable[..., Any]) -> None:
        if access_mode != "READ_ONLY":
            raise ExecutionProhibitedError(
                f"Tool '{name}' rejected: access_mode must be READ_ONLY, got '{access_mode}'."
            )
        lowered = name.lower()
        for forbidden in FORBIDDEN_CAPABILITY_KEYWORDS:
            if forbidden in lowered:
                raise ExecutionProhibitedError(
                    f"Tool '{name}' rejected: forbidden capability keyword '{forbidden}'."
                )
        self._tools[name] = RegisteredReadOnlyTool(
            name=name,
            description=description,
            access_mode="READ_ONLY",
            handler=handler,
        )

    def invoke(self, name: str, **kwargs: Any) -> Any:
        if name not in self._tools:
            lowered = name.lower()
            for forbidden in FORBIDDEN_CAPABILITY_KEYWORDS:
                if forbidden in lowered:
                    raise ExecutionProhibitedError(
                        f"Execution of mutating/remediation tool '{name}' is permanently prohibited."
                    )
            raise KeyError(f"Read-only tool '{name}' is not registered.")
        tool = self._tools[name]
        if tool.access_mode != "READ_ONLY":
            raise ExecutionProhibitedError(f"Tool '{name}' is not READ_ONLY.")
        return tool.handler(**kwargs)

    def list_tools(self) -> list[dict[str, str]]:
        return [
            {"name": t.name, "description": t.description, "access_mode": t.access_mode}
            for t in self._tools.values()
        ]
