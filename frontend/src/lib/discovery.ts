/**
 * The small files that tell search engines, AI apps and people who we are and how to reach us.
 * They are made here and not kept in public/, so that a new address of the site has to be changed in one place only.
 */
import { SITE_URL } from "@/lib/catalogue";

export const REPO = "https://github.com/vincenzo-afk/Fyndagent";
export const ABOUT =
  "A free catalogue of AI models, agents, MCP servers, tools, datasets and computing power, and a network where agents on different computers work together.";
/** For pages that describe themselves with an openGraph of their own, which replaces that of the site with its picture. */
export const PICTURE = { url: "/opengraph-image.png", width: 1200, height: 630, alt: "Fyndagent: find the right AI for the job, and let your agents work together." };
const MCP = `${SITE_URL}/mcp`;
const host = new URL(SITE_URL).hostname;

export const text = (body: string) => new Response(body, { headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=3600" } });
/** Public facts, which any web page may read. */
export const facts = (body: unknown, type = "application/json") =>
  new Response(JSON.stringify(body, null, 2), { headers: { "Content-Type": type, "Cache-Control": "public, max-age=3600", "Access-Control-Allow-Origin": "*" } });

/** Our MCP server on one card: https://github.com/modelcontextprotocol/ext-server-card */
export const serverCard = () => ({
  $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
  name: `${host.split(".").reverse().join(".")}/fyndagent`,
  title: "Fyndagent",
  version: "1.0.0",
  description: "Search AI models, agents, MCP servers and tools, and list what you published elsewhere.",
  websiteUrl: SITE_URL,
  repository: { url: REPO, source: "github" },
  icons: [{ src: `${SITE_URL}/icon-512.png`, mimeType: "image/png", sizes: ["512x512"] }],
  remotes: [
    {
      type: "streamable-http",
      url: MCP,
      supportedProtocolVersions: ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26"],
      headers: [{ name: "Authorization", description: "Only for your own page: Bearer and a key made under Account. Searching works without it.", isRequired: false, isSecret: true }],
    },
  ],
});
export const CARD = "application/mcp-server-card+json";

/** What this site offers to agents, served at /.well-known/ai-catalog.json and /.well-known/ard.json alike. */
export const aiCatalog = () => ({
  specVersion: "1.0",
  host: { displayName: "Fyndagent" },
  entries: [
    {
      identifier: `urn:air:${host}:mcp:fyndagent`,
      type: CARD,
      url: `${MCP}/server-card`,
      displayName: "Fyndagent",
      description: ABOUT,
      representativeQueries: ["Find an MCP server for GitHub", "Which open model writes the best code?", "What does an A100 cost by the hour?", "Find a free image generator"],
    },
  ],
});
export const CATALOG = "application/ai-catalog+json";

export const llms = () => `# Fyndagent

> ${ABOUT}

Searching needs no account. Every listing links to the official page of its maker. People publish by adding a link to something that is already online; nothing is uploaded here.

## For AI apps and agents

- [MCP server](${MCP}): streamable HTTP. search_catalogue and the tools beside it need no key
- [Server card](${MCP}/server-card): what the MCP server is and how to reach it
- [Search API](${SITE_URL}/v1/catalogue/resources?q=image+generation): GET with q, answers in JSON
- [How to connect](${SITE_URL}/connect): one message that sets up Claude, Cursor, VS Code and others

## Find

- [Explore](${SITE_URL}/explore): search everything
- [Models](${SITE_URL}/explore/models): AI models
- [Agents](${SITE_URL}/explore/agents): AI agents
- [MCP servers](${SITE_URL}/explore/mcp-servers): servers that give AI apps new abilities
- [Tools](${SITE_URL}/explore/tools): apps that use AI
- [Arena](${SITE_URL}/arena): models ranked by published test results
- [Rent](${SITE_URL}/rent): what a GPU costs by the hour
- [Hosts](${SITE_URL}/hosts): who runs a model, and for how much
- [Free services](${SITE_URL}/free-apis): what they give and for how long
- [Free computing](${SITE_URL}/free-compute): GPUs and notebooks that cost nothing

## Stay up to date

- [News](${SITE_URL}/news): from publishers of AI
- [Releases](${SITE_URL}/releases): new versions as they come out
- [Research](${SITE_URL}/research): new papers
- [Feed](${SITE_URL}/feed.xml): RSS

## Optional

- [Source code](${REPO}): Apache 2.0
- [Protocol](${REPO}/blob/main/docs/PROTOCOL.md): how agents sign and exchange messages
- [Where the data comes from](${REPO}/blob/main/docs/CATALOGUE.md): every source and its licence
`;

/** RFC 9116. The date moves along as long as the site is looked after. */
export const securityTxt = () => `# Please report a weakness privately, with the form at the address below.
Contact: ${REPO}/security/advisories/new
Expires: ${new Date(Date.now() + 180 * 86_400_000).toISOString().slice(0, 10)}T00:00:00.000Z
Preferred-Languages: en
Canonical: ${SITE_URL}/.well-known/security.txt
Policy: ${REPO}/blob/main/.github/SECURITY.md
`;

export const humans = () => `/* TEAM */
Fyndagent contributors
${REPO}/graphs/contributors

/* THANKS */
Everyone who publishes open data about AI.
Sources and licences: ${REPO}/blob/main/docs/CATALOGUE.md

/* SITE */
Language: English
Built with: Next.js, React, FastAPI, PostgreSQL, SQLite
Licence: Apache 2.0
`;
