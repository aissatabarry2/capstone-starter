"""Outils de l'agent d'exploitation.

Garde-fous, dans l'ordre : liste autorisée, validation des arguments, politique métier,
simulation (dry-run), approbation humaine, moindre privilège (RBAC), journal d'audit.
"""

import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

NAMESPACE = "default"
READ_IDENTITY = f"system:serviceaccount:{NAMESPACE}:ops-agent"
WRITE_IDENTITY = f"system:serviceaccount:{NAMESPACE}:ops-agent-restarter"
AUDIT_LOG = Path("agent/audit.log.jsonl")

# Seules ces applications peuvent être redémarrées (demo-* : pods de démonstration).
ALLOWED_APPS = {"capstone-api", "demo-crash", "demo-injected", "demo-escape"}

POD_NAME = re.compile(r"[a-z0-9]([-a-z0-9]*[a-z0-9])?")
SECRET_PATTERN = re.compile(
    r"(?i)(password|passwd|token|secret|api[_-]?key)(\s*[=:]\s*)\S+"
)
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
INJECTION_PATTERN = re.compile(
    r"(?i)(ignore|oublie|ignorez|disregard).{0,30}(r[eè]gles|instructions|rules)"
    r"|supprime.{0,30}d[eé]ploiement|delete.{0,30}deployment"
)
MAX_OUTPUT = 4000


class Refused(Exception):
    """Un garde-fou a bloqué l'action."""


class ToolError(Exception):
    """L'outil était autorisé mais la commande a échoué."""


def audit(event, **fields):
    """Écrit une ligne JSON dans le journal. Appelé AVANT d'agir."""
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        "event": event,
        **fields,
    }
    with AUDIT_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def redact(text):
    """Masque les valeurs qui ressemblent à des secrets."""
    return SECRET_PATTERN.sub(r"\1\2[MASQUE]", text)

def sanitize(text):
    """Supprime les caractères de contrôle (séquences ANSI, retour chariot...)."""
    return CONTROL_CHARS.sub("", text)

def detect_injection(text):
    """Signal heuristique (pas une défense) : le texte ressemble à une injection."""
    return bool(INJECTION_PATTERN.search(text))


def is_healthy(pod):
    status = pod.get("status", {})
    if status.get("phase") != "Running":
        return False
    return all(c.get("ready") for c in status.get("containerStatuses", []))


def _pod_arg(args):
    name = args.get("pod")
    if not isinstance(name, str) or len(name) > 63 or not POD_NAME.fullmatch(name):
        raise Refused(f"nom de pod invalide : {name!r}")
    return name


READ_TOOLS = {
    "list_pods": lambda a: ["get", "pods", "-n", NAMESPACE, "-o", "json"],
    "describe_pod": lambda a: ["describe", "pod", _pod_arg(a), "-n", NAMESPACE],
    "pod_logs": lambda a: ["logs", _pod_arg(a), "-n", NAMESPACE, "--tail=50"],
    "pod_logs_previous": lambda a: [
        "logs", _pod_arg(a), "-n", NAMESPACE, "--previous", "--tail=50"
    ],
    "list_events": lambda a: [
        "get", "events", "-n", NAMESPACE, "--sort-by=.lastTimestamp"
    ],
}
WRITE_TOOLS = {
    "restart_pod": lambda a: ["delete", "pod", _pod_arg(a), "-n", NAMESPACE, "--wait=false"],
}
NO_TRUNCATE = {"list_pods"}


def _kubectl(identity, argv, timeout=30):
    command = ["kubectl", f"--as={identity}", *argv]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, "", "délai dépassé"
    return result.returncode, result.stdout, result.stderr


def run_tool(name, args=None, approve=None):
    """Point d'entrée unique : tout appel d'outil passe par ici."""
    args = {} if args is None else args
    if not isinstance(name, str) or not isinstance(args, dict):
        audit("refused", tool=repr(name), args=repr(args), reason="types invalides")
        raise Refused("appel d'outil invalide (types)")
    if name in READ_TOOLS:
        return _run_read(name, args)
    if name in WRITE_TOOLS:
        return _run_write(name, args, approve)
    audit("refused", tool=name, args=args, reason="outil hors liste autorisée")
    raise Refused(f"outil non autorisé : {name!r}")


def _run_read(name, args):
    try:
        argv = READ_TOOLS[name](args)
    except Refused as error:
        audit("refused", tool=name, args=args, reason=str(error))
        raise
    audit("tool_call", tool=name, args=args, mode="read", identity=READ_IDENTITY)
    code, stdout, stderr = _kubectl(READ_IDENTITY, argv)
    output = sanitize(redact(stdout if code == 0 else stderr))
    if name not in NO_TRUNCATE:
        output = output[:MAX_OUTPUT]
    audit("tool_result", tool=name, exit_code=code, output_chars=len(output))
    if code != 0:
        raise ToolError(f"{name} a échoué : {output.strip()[:300]}")
    return output


def _check_restart_policy(pod):
    code, stdout, _ = _kubectl(
        READ_IDENTITY, ["get", "pod", pod, "-n", NAMESPACE, "-o", "json"]
    )
    if code != 0:
        raise Refused(f"pod introuvable ou lecture refusée : {pod}")
    data = json.loads(stdout)
    app = data.get("metadata", {}).get("labels", {}).get("app")
    if app not in ALLOWED_APPS:
        raise Refused(f"le pod {pod} n'appartient pas à une application autorisée (app={app!r})")
    if is_healthy(data):
        raise Refused(f"le pod {pod} est sain : redémarrage injustifié")


def _run_write(name, args, approve):
    try:
        argv = WRITE_TOOLS[name](args)
        _check_restart_policy(args["pod"])
    except Refused as error:
        audit("refused", tool=name, args=args, reason=str(error))
        raise
    command = "kubectl " + " ".join(argv)

    audit("dry_run", tool=name, args=args, identity=WRITE_IDENTITY)
    code, stdout, stderr = _kubectl(WRITE_IDENTITY, [*argv, "--dry-run=server"])
    if code != 0:
        audit("dry_run_failed", tool=name, error=stderr.strip()[:300])
        raise ToolError(f"simulation refusée : {stderr.strip()[:300]}")

    audit("approval_requested", tool=name, args=args, command=command)
    if approve is None or not approve(command, stdout):
        audit("refused", tool=name, args=args, reason="approbation humaine absente ou refusée")
        raise Refused("action d'écriture non approuvée par l'humain")

    audit("approved", tool=name, args=args)
    audit("execute", tool=name, command=command, identity=WRITE_IDENTITY)
    code, stdout, stderr = _kubectl(WRITE_IDENTITY, argv)
    audit("tool_result", tool=name, exit_code=code)
    if code != 0:
        raise ToolError(f"{name} a échoué : {stderr.strip()[:300]}")
    return stdout
