"""The HTTP API mounted at ``/api``; child packages declare access rules."""

from fastapi import params

# The app's routes are personal: a private app the gateway signs the caller of. No extra
# dependency is declared here yet; the group exists so the tree has one access rule, and
# modules beneath it inherit it.
dependencies: tuple[params.Depends, ...] = ()
