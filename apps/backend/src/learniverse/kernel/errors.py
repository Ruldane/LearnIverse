"""Failures that every layer names the same way."""


class Unavailable(Exception):
    """Something this process depends on does not answer. Trying again later can work."""
