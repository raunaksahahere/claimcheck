__version__ = "0.2.0"


def check(source: str, summary: str, **kw):
    """Verify a summary against its source note. See claimcheck.pipeline.check."""
    from .pipeline import check as _check
    return _check(source, summary, **kw)


__all__ = ["check", "__version__"]
