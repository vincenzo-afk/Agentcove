"""The project's name of today in the addresses of agents and in its own two listings.

Revision ID: 042
Revises: 041
"""

from typing import Sequence, Union

from alembic import op

revision: str = "042"
down_revision: Union[str, None] = "041"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = ("name", "publisher", "summary", "description", "repo_url", "website_url", "install", "search_text")
CHANGES = [("vincenzo-afk/InterAgent-Protocol", "vincenzo-afk/Agentcove"), ("vincenzo-afk/interagent-protocol", "vincenzo-afk/agentcove"),
           ("InterAgent Protocol", "Agentcove"), ("interagentprotocol", "agentcove"), ("iap-mcp", "agentcove-mcp"), ("IAP_", "AGENTCOVE_")]
SLUGS = [("interagent-protocol", "agentcove"), ("interagent-protocol-mcp-server", "agentcove-mcp-server")]


def _listings(changes: list[tuple[str, str]], slugs: list[tuple[str, str]]) -> None:
    for before, after in slugs:
        for column in COLUMNS:
            value = column
            for old, new in changes:
                value = f"replace({value}, '{old}', '{new}')"
            op.execute(f"UPDATE catalogue_resources SET {column} = {value} WHERE slug = '{before}'")
        # last, because the row is found by it; not when something else has that name already
        op.execute(f"UPDATE catalogue_resources SET slug = '{after}' WHERE slug = '{before}' AND NOT EXISTS (SELECT 1 FROM catalogue_resources WHERE slug = '{after}')")


def upgrade() -> None:
    op.execute("UPDATE agents SET did = 'did:agentcove:' || substr(did, 9) WHERE did LIKE 'did:iap:%'")
    _listings(CHANGES, SLUGS)


def downgrade() -> None:
    _listings([(new, old) for old, new in CHANGES], [(after, before) for before, after in SLUGS])
    op.execute("UPDATE agents SET did = 'did:iap:' || substr(did, 15) WHERE did LIKE 'did:agentcove:%'")
