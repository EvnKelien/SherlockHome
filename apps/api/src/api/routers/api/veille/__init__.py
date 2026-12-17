"""Veille immobilière routes. A personal, single-user app: the subtree is anonymous."""

from fastapi import params

dependencies: tuple[params.Depends, ...] = ()
