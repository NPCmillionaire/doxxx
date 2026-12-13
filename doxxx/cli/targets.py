"""Resolve which scan target the CLI arguments describe."""

from doxxx.core.phone import detect_target_kind, normalize_phone, normalize_region

def resolve_target(args) -> tuple:
    """Resolve the positional target and -u/-e/-ph into (kind, value).

    Returns (None, None) when no single target was given.
    """
    flags = [
        ("username", args.username),
        ("email", args.email),
        ("phone", args.phone),
    ]
    given = [(kind, value) for kind, value in flags if value]
    has_file = any(
        getattr(args, attr, None)
        for attr in ("username_file", "email_file", "phone_file")
    )
    kind: str
    value: str
    region = normalize_region(getattr(args, "region", None))
    if args.target and (given or has_file):
        raise ValueError("use either a positional target or a target flag, not both")
    if args.target:
        kind, value = detect_target_kind(args.target, region=region)
    elif given:
        kind, value = given[0]
    else:
        return None, None
    if kind == "phone":
        normalized = normalize_phone(value, region=region)
        if not normalized:
            raise ValueError(f"Invalid phone number: {value}")
        value = normalized
    return kind, value


def _csv_names(value) -> tuple:
    """Split a repeatable, comma-separated -m/-c value into names."""
    if not value:
        return ()
    raw = ",".join(value) if isinstance(value, list) else value
    return tuple(name.strip() for name in raw.split(",") if name.strip())
