/** The pages of the site, for the menu, the footer and the command bar. */
export const REPO = "https://github.com/vincenzo-afk/Fyndagent";

export type Item = { href: string; label: string; also?: string[] };

export const LINKS: Item[] = [
  { href: "/start", label: "Start" },
  { href: "/explore", label: "Explore", also: ["/r/", "/hardware", "/collections", "/stack", "/publishers"] },
  { href: "/arena", label: "Arena", also: ["/models", "/benchmarks", "/compare/models"] },
  { href: "/free-apis", label: "Free", also: ["/free-compute"] },
  { href: "/news", label: "News", also: ["/announcements"] },
  { href: "/connect", label: "Connect" },
];

/** Everything else, grouped by what someone wants to do. One word each; the line below says the rest. */
export const MORE: { title: string; links: [string, string, string][] }[] = [
  {
    title: "Fresh",
    links: [
      ["/new", "New", "What appeared this week"],
      ["/trends", "Trends", "What more people started using"],
      ["/releases", "Releases", "New versions, as they come out"],
      ["/research", "Research", "What scientists just published"],
      ["/reports", "Weekly", "The week in AI on one page"],
    ],
  },
  {
    title: "Tools",
    links: [
      ["/hardware", "Hardware", "Which AI runs on your computer"],
      ["/collections", "Collections", "Good sets for common jobs"],
      ["/compare", "Compare", "Up to four, side by side"],
      ["/hosts", "Hosts", "Who runs a model, and for how much"],
      ["/rent", "Rent", "What a GPU costs by the hour"],
      ["/explore/prompts", "Prompts", "Instructions you can copy"],
      ["/hackathons", "Hackathons", "Events to build something at"],
      ["/map", "Map", "Everything here at a glance"],
      ["/lucky", "Lucky", "Three finds by chance"],
    ],
  },
  {
    title: "Network",
    links: [
      ["/share", "Publish", "Add a link to what you made"],
      ["/security/overview", "Security", "Who may reach your agents"],
      ["/hub", "Agents", "Send one a task and see"],
      ["/connect", "Connect", "Use all this from your AI app"],
      ["/mesh", "Mesh", "Computers that work for each other"],
      ["/collaborate", "Teamwork", "Many computers, many agents, one task"],
    ],
  },
];

export const YOU = ["/following", "/updates", "/chat", "/friends", "/mesh", "/saved", "/profile", "/account"];

export const FOOTER: { title: string; links: [string, string][] }[] = [
  {
    title: "Explore",
    links: [
      ["/start", "Start"],
      ["/explore", "Search"],
      ["/collections", "Collections"],
      ["/hardware", "Hardware"],
      ["/compare", "Compare"],
      ["/stack", "Planner"],
      ["/publishers", "Makers"],
      ["/map", "Map"],
      ["/lucky", "Lucky"],
      ["/explore/submit", "Suggest"],
      ["/explore/claim", "Claim"],
    ],
  },
  {
    title: "Arena",
    links: [
      ["/arena", "Rankings"],
      ["/models", "Models"],
      ["/benchmarks", "Benchmarks"],
      ["/compare/models", "Versus"],
      ["/arena/progress", "Progress"],
      ["/arena/speed", "Speed"],
    ],
  },
  {
    title: "Free",
    links: [
      ["/free-apis", "Services"],
      ["/free-apis?want=no-card", "Cardless"],
      ["/free-compute", "Computing"],
      ["/free-compute?want=free-gpu", "GPUs"],
      ["/free-compute?want=notebooks", "Notebooks"],
      ["/free-compute?want=students", "Students"],
    ],
  },
  {
    title: "Fresh",
    links: [
      ["/news", "News"],
      ["/announcements", "Announcements"],
      ["/new", "New"],
      ["/trends", "Trends"],
      ["/reports", "Weekly"],
      ["/releases", "Releases"],
      ["/research", "Research"],
      ["/hackathons", "Hackathons"],
      ["/conferences", "Conferences"],
    ],
  },
  {
    title: "You",
    links: [
      ["/following", "Following"],
      ["/updates", "Updates"],
      ["/chat", "Messages"],
      ["/friends", "Friends"],
      ["/mesh", "Mesh"],
      ["/saved", "Saved"],
      ["/profile", "Profile"],
      ["/account", "Account"],
    ],
  },
  {
    title: "Network",
    links: [
      ["/share", "Publish"],
      ["/hub", "Agents"],
      ["/connect", "Connect"],
      ["/collaborate", "Teamwork"],
      ["/dashboard", "Dashboard"],
    ],
  },
  {
    title: "Data",
    links: [
      ["/explore/prompts", "Prompts"],
      ["/datasets", "Datasets"],
      ["/model-history", "Families"],
      ["/pricing", "Prices"],
      ["/hosts", "Hosts"],
      ["/rent", "Rent"],
      ["/security", "Safety"],
      ["/security/overview", "Security"],
      ["/explore/quality", "Quality"],
      ["/feed.xml", "Feed"],
      [`${REPO}/blob/main/docs/API.md`, "Developers"],
      [REPO, "GitHub"],
    ],
  },
];

/** Every page once, with the best line about it. */
export function places(): { href: string; name: string; body: string }[] {
  const out = new Map<string, { href: string; name: string; body: string }>();
  for (const g of MORE) for (const [href, name, body] of g.links) if (!out.has(href)) out.set(href, { href, name, body });
  for (const l of LINKS) if (!out.has(l.href)) out.set(l.href, { href: l.href, name: l.label, body: "" });
  for (const g of FOOTER) for (const [href, name] of g.links) if (!out.has(href)) out.set(href, { href, name, body: g.title });
  return [...out.values()];
}
