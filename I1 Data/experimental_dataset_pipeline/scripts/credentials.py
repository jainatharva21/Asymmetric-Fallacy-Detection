"""Private credential loading. Never log values, parse arbitrary .env files or alter model settings."""
from contextlib import redirect_stderr, redirect_stdout
import io
import os
import stat

import pipeline as base

KEY_FILE = base.REPO / 'api_key.env'


def _validate(value):
    if not isinstance(value, str) or not value or any(c.isspace() or ord(c) < 33 or ord(c) == 127 for c in value):
        raise ValueError('OPENAI_API_KEY is missing or has invalid whitespace/control characters; value suppressed')
    return value


def _read_dotenv(path):
    try:
        from dotenv import dotenv_values
    except ImportError:
        raise ValueError('Install the pinned pipeline requirements to enable the api_key.env fallback') from None
    try:
        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, 'r', encoding='utf-8-sig') as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > 32768:
                raise ValueError('Invalid credential file')
            if os.name == 'posix' and (metadata.st_uid != os.getuid() or metadata.st_mode & 0o077):
                raise ValueError('Credential file must be owned by the current user with owner-only permissions')
            # Suppress dependency diagnostics; neither malformed input nor exceptions may echo credentials.
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                values = dotenv_values(stream=stream, interpolate=False, verbose=False)
        return values.get('OPENAI_API_KEY')
    except Exception:
        raise ValueError('Unable to read api_key.env securely; verify its format and owner-only permissions; contents suppressed') from None


def load_api_key():
    existing = os.environ.get('OPENAI_API_KEY', '')
    if existing and existing.strip():
        return _validate(existing)
    if KEY_FILE.is_symlink() or not KEY_FILE.is_file():
        raise ValueError('Set OPENAI_API_KEY in the environment or provide the ignored project-root api_key.env; no key displayed')
    value = _validate(_read_dotenv(KEY_FILE))
    # Parse only this key. Unrelated dotenv variables and ${...} expansion never change runtime settings.
    current = os.environ.get('OPENAI_API_KEY', '')
    if current and current.strip():
        return _validate(current)
    os.environ['OPENAI_API_KEY'] = value
    return value
