"""Failures that every layer names the same way."""


class Unavailable(Exception):
    """Something this process depends on does not answer. Trying again later can work."""


class NoActiveProfile(Exception):
    """No child is learning in this session, or their profile is out of reach."""


class RequestReused(Exception):
    """This request identifier already served for something else."""
