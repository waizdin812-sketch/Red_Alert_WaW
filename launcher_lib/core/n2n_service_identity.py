"""Stable, per-install identity for Windows n2n services."""
import hashlib
import os


def service_instance_suffix(install_dir):
    """Return a short, service-name-safe suffix stable for one install path."""
    normalized = os.path.normcase(os.path.realpath(os.path.abspath(install_dir)))
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:10]
