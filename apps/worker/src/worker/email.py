"""The daily email, sent through Mailjet's send API with the workspace's credentials."""

import httpx
import structlog

from env.veille import env as veille_env

logger = structlog.get_logger("veille.email")

MAILJET_SEND_URL = "https://api.mailjet.com/v3.1/send"


def email_configured() -> bool:
    return bool(veille_env.email_recipient and veille_env.email_from
                and veille_env.mailjet_api_key and veille_env.mailjet_secret_key)


async def send_email(*, subject: str, text: str) -> bool:
    """Send one plain-text email; False when the credentials are absent or Mailjet refuses."""
    if not email_configured():
        logger.info("email_skipped", reason="credentials_absentes")
        return False
    payload = {
        "Messages": [
            {
                "From": {"Email": veille_env.email_from, "Name": "SherlockHome"},
                "To": [{"Email": veille_env.email_recipient}],
                "Subject": subject,
                "TextPart": text,
            }
        ]
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            MAILJET_SEND_URL,
            json=payload,
            auth=(veille_env.mailjet_api_key or "", veille_env.mailjet_secret_key or ""),
        )
        if response.status_code != 200:
            logger.warning("email_refuse", status=response.status_code, body=response.text[:200])
            return False
        return True
