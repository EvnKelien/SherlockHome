"""Settings the daily veille reads: the email recipient and sender, the Mailjet credentials and
the optional JSON endpoint that publishes the average mortgage rates.

The Mailjet keys are workspace secrets: they are set in Studio, never in a file.
"""

from typing import Annotated

from env import WorkspaceSecret, _base

__all__ = ["env"]


class Env(_base.BaseEnv):
    # Where the daily summary goes; empty disables the email entirely.
    email_recipient: str = ""
    # The sender Mailjet will use; it has to be a validated sender of the Mailjet account.
    email_from: str = ""
    mailjet_api_key: Annotated[str | None, WorkspaceSecret()] = None
    mailjet_secret_key: Annotated[str | None, WorkspaceSecret()] = None
    # Optional JSON endpoint of average rates, {"taux_15_ans": .., "taux_20_ans": ..,
    # "taux_25_ans": ..}. Set it to bypass the scraper's reference page.
    taux_immobilier_url: str = ""


env = Env()
