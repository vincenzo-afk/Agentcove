/**
 * The words people see for the words the catalogue uses. The API keeps its own
 * names; everything here is display only, and a page that shows a plain name
 * keeps the technical one next to it or under "Technical details".
 */

export interface Topic {
  name: string;
  body: string;
  /** What people in the field call it, shown small beside the plain name when it differs. */
  tech?: string;
  /** Mostly of use to people who write software. */
  builders?: true;
}

export const TOPICS: Record<string, Topic> = {
  agents: { name: "Agents", body: "Helpers that carry out a task for you, step by step." },
  tools: { name: "Apps", tech: "AI tools", body: "Ready-to-use services for images, video, sound, documents and search." },
  workflows: { name: "Automations", tech: "Workflows", body: "Recipes that do repetitive work, such as sorting email or filling in a sheet." },
  plugins: { name: "Add-ons", tech: "Plugins & extensions", body: "Add AI to the browser, editor or app you already use." },
  "mcp-servers": { name: "Connectors", tech: "MCP servers", body: "Let an AI assistant use your other apps, files and services." },
  skills: { name: "Skills", tech: "Agent skills", body: "Extra know-how you can give to an AI assistant." },
  prompts: { name: "Prompts", body: "Ready-made instructions to copy: for pictures, video, music, writing, work and code." },
  models: { name: "Models", body: "The engines behind AI apps: for writing, pictures, sound and more." },
  voice: { name: "Voice", tech: "Speech & voice", body: "Turn speech into text, read text aloud or talk to an AI." },
  browsers: { name: "Browsers", tech: "AI browsers", body: "Browsers and helpers that search, click and fill in pages for you." },
  "coding-agents": { name: "Coding", tech: "Coding agents", body: "AI that writes, explains and fixes code." },
  "low-code": { name: "No-code", tech: "Low-code platforms", body: "Make your own chatbot or AI app by dragging and clicking." },
  "local-inference": { name: "Offline", tech: "Local inference", body: "Apps that run AI on your own machine, so your data stays with you." },

  frameworks: { name: "Frameworks", tech: "Agent frameworks", body: "Code kits for making your own AI agents.", builders: true },
  sdks: { name: "Libraries", tech: "Agent SDKs", body: "Libraries for adding agents to software you write.", builders: true },
  orchestration: { name: "Orchestration", tech: "Orchestration", body: "Make several agents and tools work together reliably.", builders: true },
  integrations: { name: "Integrations", tech: "Integration platforms", body: "Connect AI to databases, company software and online services.", builders: true },
  ui: { name: "Interfaces", tech: "UI components", body: "Ready-made screens and pieces for AI apps.", builders: true },
  rag: { name: "Documents", tech: "RAG", body: "Let an AI look things up in your own files before it answers.", builders: true },
  memory: { name: "Memory", tech: "Memory systems", body: "Help an AI remember earlier conversations and facts.", builders: true },
  "vector-databases": { name: "Databases", tech: "Vector databases", body: "Databases that find similar things, not only the same words.", builders: true },
  datasets: { name: "Datasets", tech: "Datasets", body: "Text, pictures, sound and code for teaching and testing AI.", builders: true },
  research: { name: "Research", tech: "Research", body: "Papers and the code that goes with them.", builders: true },
  evaluation: { name: "Benchmarks", tech: "Evaluation & benchmarks", body: "Measure how well a model or agent does its job.", builders: true },
  observability: { name: "Monitoring", tech: "Observability", body: "See what an AI app did, what it cost and where it failed.", builders: true },
  security: { name: "Safety", tech: "Security & guardrails", body: "Test AI apps for weak spots and keep them within limits.", builders: true },
  providers: { name: "Providers", tech: "Model providers", body: "Companies that run AI models for you online.", builders: true },
  compute: { name: "Computing", tech: "GPU & compute", body: "Powerful machines for training or running AI, by the hour.", builders: true },
  tooling: { name: "Training", tech: "Tooling", body: "Train, adjust, shrink and publish AI models.", builders: true },
  "skill-packaging": { name: "Packaging", tech: "Skill packaging", body: "Formats, stores and safety checks for assistant skills.", builders: true },
  harness: { name: "Sandboxes", tech: "Agent harnesses", body: "Closed-off spaces and permission systems for agents.", builders: true },
};

const sentence = (v: string) => v.replace(/[-_]/g, " ").replace(/^\p{Ll}/u, (c) => c.toUpperCase());

export const topicName = (slug: string) => TOPICS[slug]?.name ?? sentence(slug);

/** Singular, for "what is this" on a card. */
const ONE: Record<string, string> = {
  agents: "Agent",
  tools: "App",
  workflows: "Automation",
  plugins: "Add-on",
  "mcp-servers": "Connector",
  skills: "Skill",
  models: "Model",
  prompts: "Prompt",
  voice: "Voice",
  browsers: "Browser",
  "coding-agents": "Coding",
  "low-code": "No-code",
  "local-inference": "Offline",
  frameworks: "Framework",
  sdks: "Library",
  ui: "Interface",
  datasets: "Dataset",
  providers: "Provider",
};
export const oneOf = (slug: string) => ONE[slug] ?? topicName(slug);

/** Goals people arrive with, and the place that serves each best. */
export const GOALS: { title: string; body: string; href: string }[] = [
  { title: "Write", body: "Emails, posts, reports and translations.", href: "/explore?q=writing+assistant" },
  { title: "Images", body: "Create pictures and logos, or edit photos.", href: "/explore?q=image+generator" },
  { title: "Video", body: "Create, cut or caption a clip.", href: "/explore?q=video+generator" },
  { title: "Transcribe", body: "Turn meetings, interviews and voice notes into text.", href: "/explore?q=meeting+transcription" },
  { title: "Documents", body: "Get answers from your PDFs and notes.", href: "/explore?q=chat+with+pdf" },
  { title: "Automate", body: "Hand over routine email, spreadsheets and reminders.", href: "/explore?q=email+automation" },
  { title: "Research", body: "Search the web and gather sources.", href: "/explore/agents?q=research+assistant" },
  { title: "Code", body: "Write, explain and fix programs.", href: "/explore/coding-agents" },
  { title: "Chatbots", body: "For a website or a team, without code.", href: "/explore/low-code?q=chatbot" },
  { title: "Private", body: "Run AI on your own computer, even offline.", href: "/hardware" },
];

/** For people who meet a category for the first time: what others use it for, and how to choose. */
export const GUIDE: Record<string, { uses: [string, string, string]; choose: string }> = {
  agents: { uses: ["Plan a trip and compare the prices", "Answer customers' questions day and night", "Gather facts from many websites into one report"], choose: "Begin with one that asks you before it acts. Check what it may open, such as your email or files, and give it only what the job needs." },
  tools: { uses: ["Remove the background from a photo", "Turn a recording into written notes", "Write, shorten or translate a text"], choose: "Look at the price first: many are free for a few tries a day. Try the same picture or text in two of them and keep the better one." },
  workflows: { uses: ["Save every invoice from your email to a folder", "Post to several social networks at once", "Get a summary of the news every morning"], choose: "Pick one made for a service you already use. Run it once with something unimportant before you let it work alone." },
  plugins: { uses: ["Ask questions about the page you are reading", "Fix your spelling in any text box", "Get suggestions while you write in your editor"], choose: "Install add-ons from the official store of your browser or editor, and read which pages and files they want to see." },
  "mcp-servers": { uses: ["Let your assistant read your calendar", "Search your notes and files by asking", "Have it update a spreadsheet or a task list"], choose: "Prefer the one made by the service itself. Check that it works with your AI app, and begin with reading only." },
  skills: { uses: ["Teach an assistant your company's writing style", "Make tidy slides or spreadsheets every time", "Follow a checklist without forgetting a step"], choose: "Open the skill and read it: it is ordinary text. Use only skills you understand, from makers you trust." },
  prompts: { uses: ["Make a picture in a style you like", "Plan a video shot by shot", "Get a better letter, plan or program"], choose: "Copy one, paste it into your AI app and replace what stands in brackets. Change one thing at a time until the result fits." },
  models: { uses: ["Chat, write and translate", "Create pictures, speech or video", "Understand photos, sound and long documents"], choose: "Bigger is usually smarter, but slower and more expensive. If you only want to chat, an app is easier: a model needs a program around it." },
  voice: { uses: ["Write down what was said in a meeting", "Listen to an article instead of reading it", "Talk to an assistant hands-free"], choose: "Listen to a sample in your own language first. Ask people before you record or copy their voice." },
  browsers: { uses: ["Fill in a long form for you", "Compare prices in several shops", "Collect information from many pages"], choose: "Watch the first few runs. Do not let it near your bank or passwords, and pick one that stops and asks before it buys or sends." },
  "coding-agents": { uses: ["Build a small website from a description", "Explain a program you did not write", "Find and fix a mistake"], choose: "Choose by where you work: in an editor, in a terminal or online. Keep a copy of your project before it changes files." },
  "low-code": { uses: ["Make a chatbot for your website", "Build a form that sorts its own answers", "Join two services without programming"], choose: "See what the free plan includes and whether you can take your work with you. Begin from a ready-made example." },
  "local-inference": { uses: ["Chat without an internet connection", "Work with private documents", "Try many models without paying for each answer"], choose: "Your memory decides what runs. Check your computer first, then begin with an app that has a normal window and buttons." },
  frameworks: { uses: ["Build an assistant for your own product", "Let an AI use your company's tools", "Test different models without starting again"], choose: "Pick the one for your programming language with recent updates and clear examples. The smallest one that does the job is easiest to keep." },
  sdks: { uses: ["Add a chat window to your app", "Send questions to a model from your code", "Switch between several AI companies"], choose: "Take the official library of the service you use when there is one. Check its last update and its licence." },
  orchestration: { uses: ["Let one agent research and another one write", "Run many small jobs at the same time", "Try again by itself when a step fails"], choose: "Begin with one agent. Add a second only when the first cannot do it, and choose something that shows you every step." },
  integrations: { uses: ["Talk to an AI in WhatsApp, Slack or Telegram", "Control your home by asking", "Bring customer data into an assistant"], choose: "Check that both services are supported in the plan you have, and which data goes to whom." },
  ui: { uses: ["Give a model a friendly chat window", "Show answers with sources and pictures", "Use several models from one screen"], choose: "Some are finished apps, others are parts for programmers. The description says which. Try the demo when there is one." },
  rag: { uses: ["Ask questions about your PDFs", "Search a company handbook by meaning", "Get answers that say where they come from"], choose: "Try it with ten questions whose answers you know. Good ones show the page an answer came from and say so when they find nothing." },
  memory: { uses: ["Continue yesterday's conversation", "Remember what a customer likes", "Keep notes that an assistant can use later"], choose: "Ask where the memories are kept and how you delete one. That matters more than how much fits." },
  "vector-databases": { uses: ["Find texts that mean the same in other words", "Suggest similar products or pictures", "Give an assistant fast access to many documents"], choose: "For a few thousand documents a small one inside your program is enough. A separate server pays off with millions." },
  datasets: { uses: ["Teach a model something new", "Compare models on the same questions", "Study how people write and speak"], choose: "Read the licence and how the data was collected. Look at twenty rows yourself before you use it." },
  research: { uses: ["Learn how a new method works", "Find the program that belongs to a paper", "Follow what happens in one field"], choose: "Read the summary first. A paper with its program, used by others, is easier to trust than a claim alone." },
  evaluation: { uses: ["Find out which model is best for your task", "Notice when an update made answers worse", "Test an assistant before customers meet it"], choose: "Your own questions tell you more than a famous test. Take a tool that lets you add them easily." },
  observability: { uses: ["See what every answer cost", "Find the step where an agent went wrong", "Get a warning when costs jump"], choose: "Check that it works with what you already use, and whether your users' questions leave your own computers." },
  security: { uses: ["Stop tricks hidden in web pages and files", "Keep private data out of answers", "Test an assistant like an attacker would"], choose: "No single tool stops everything. Combine a filter with few permissions, and test again after every change." },
  providers: { uses: ["Use a large model without a large computer", "Compare what companies charge for the same model", "Have a second company ready when one is down"], choose: "Compare the price, how much text it takes at once, and what happens to your data. Begin with a small prepaid amount." },
  compute: { uses: ["Train a model over a weekend", "Run a model too large for your own computer", "Make many pictures or videos quickly"], choose: "Look at the memory first, then at the price by the hour. Switch the machine off when you finish: it costs money while it stands still." },
  tooling: { uses: ["Teach a model your own examples", "Make a model small enough for a phone", "Keep track of what you tried"], choose: "See if a better instruction already solves it: training is the last step. Then pick a tool that supports your model and graphics card." },
  "skill-packaging": { uses: ["Share instructions with your team", "Check a skill before you install it", "Use the same instructions in several AI apps"], choose: "Prefer formats that more than one app can read, and tools that show what is inside before anything runs." },
  harness: { uses: ["Let an AI run programs without risk to your computer", "Decide what an agent may do and what not", "Give several agents a workplace each"], choose: "Check what it really shuts off: files, internet or both. A closed box online is safer than a rule on your own computer." },
};

/** Pages that help with what a category holds: word, what it does, address. */
export const HELPERS: Record<string, [string, string, string][]> = {
  prompts: [["Shared", "Prompts people added here", "/prompts"], ["Add", "Share one of yours", "/prompts/submit"]],
  providers: [["Hosts", "Who runs a model, and for how much", "/hosts"], ["Prices", "How prices changed", "/pricing"], ["Free", "Services that cost nothing", "/free-apis"]],
  compute: [["Rent", "What a GPU costs by the hour", "/rent"], ["Free", "Computers that cost nothing", "/free-compute"], ["Hardware", "What your own computer can run", "/hardware"]],
  "local-inference": [["Hardware", "What your own computer can run", "/hardware"], ["Rent", "A larger GPU by the hour", "/rent"]],
  "vector-databases": [["Hosts", "Who runs embedding models", "/hosts?q=embed"], ["Planner", "One pick for every part", "/stack"]],
  rag: [["Hosts", "Who runs embedding models", "/hosts?q=embed"], ["Planner", "One pick for every part", "/stack"]],
  memory: [["Planner", "One pick for every part", "/stack"], ["Mesh", "Computers that work for each other", "/mesh"]],
  evaluation: [["Benchmarks", "Tests and who leads them", "/benchmarks"], ["Arena", "Which models people prefer", "/arena"]],
  observability: [["Hosts", "Find a cheaper host", "/hosts"], ["Speed", "How fast models answer", "/arena/speed"]],
  security: [["Safety", "Known problems in AI software", "/security"]],
  orchestration: [["Teamwork", "Many agents, one task", "/collaborate"], ["Mesh", "Computers that work for each other", "/mesh"]],
  harness: [["Mesh", "Computers that work for each other", "/mesh"], ["Teamwork", "Many agents, one task", "/collaborate"]],
  frameworks: [["Planner", "One pick for every part", "/stack"], ["Releases", "New versions, as they come out", "/releases"]],
  sdks: [["Hosts", "Who runs a model, and for how much", "/hosts"], ["Releases", "New versions, as they come out", "/releases"]],
  "skill-packaging": [["Prompts", "Instructions you can copy", "/explore/prompts"]],
  "low-code": [["Planner", "One pick for every part", "/stack"], ["Free", "Services that cost nothing", "/free-apis"]],
  browsers: [["Agents", "Send one a task and see", "/hub"], ["Planner", "One pick for every part", "/stack"]],
  ui: [["Hosts", "Who runs the model behind it", "/hosts"], ["Hardware", "What your own computer can run", "/hardware"]],
  integrations: [["Connect", "Use all this from your AI app", "/connect"], ["Free", "Services that cost nothing", "/free-apis"]],
};

export interface Plain {
  label: string;
  help?: string;
}

/** Filter names. The ones in BASIC are shown first; the rest wait under "More filters". */
export const FILTERS: Record<string, Plain> = {
  pricing: { label: "Price" },
  license_class: { label: "Am I free to reuse it?", help: "Open source means anyone may use, change and share it. Always read the licence before you sell something built on it." },
  maintenance_status: { label: "Is it kept up to date?" },
  information_status: { label: "Who provided the details?" },
  source: { label: "Found on" },
  functions: { label: "What it does" },
  tasks: { label: "What it is good at" },
  modalities: { label: "Works with" },
  agent_type: { label: "What it helps with" },
  surfaces: { label: "Where you use it" },
  platform: { label: "Made for" },
  host: { label: "Adds to" },
  os: { label: "Your computer" },
  supported_agents: { label: "Works with" },
  clients: { label: "Tested with" },
  hardware: { label: "Runs on" },
  deployment: { label: "Where it runs" },
  availability: { label: "How you can get it" },
  autonomy: { label: "How independent is it?" },
  trigger: { label: "What starts it" },
  complexity: { label: "How hard is it to set up?" },
  languages: { label: "Programming language" },
  auth: { label: "Sign-in needed" },
  install: { label: "How to install it" },
  transports: { label: "Connection type", help: "stdio runs on your computer; the others connect over the internet." },
  quantizations: { label: "Compressed versions", help: "Smaller files that need less memory, at some cost in quality." },
  inference_engines: { label: "Works with these apps", help: "The program that loads and runs the model." },
  parameters_b: { label: "Model size", help: "Bigger models are usually more capable and need more memory." },
  context_window: { label: "How much it can read at once" },
  size_category: { label: "Number of records" },
  import_format: { label: "File format" },
  formats: { label: "Model file types" },
  access: { label: "Who can download it" },
  registry: { label: "Where it is published" },
  engines: { label: "Browser type" },
  skill_format: { label: "Format" },
  nodes: { label: "Number of steps" },
  connectors: { label: "Number of apps it connects" },
  human_approval: { label: "Asks before it acts" },
  memory: { label: "Remembers earlier work" },
  browser_use: { label: "Can use a web browser" },
  computer_use: { label: "Can use a computer" },
  mcp_support: { label: "Works with app connectors (MCP)" },
  source_available: { label: "Code is public" },
  self_hostable: { label: "Can run on your own machine" },
  free_tier: { label: "Has a free plan" },
  official: { label: "Made by the service itself" },
  remote: { label: "Nothing to install" },
  api: { label: "Can be used from code (API)" },
  sdk: { label: "Has a code library (SDK)" },
  needs_network: { label: "Needs internet" },
  needs_code_execution: { label: "Runs code" },
  tool_calling: { label: "Can use tools" },
  structured_output: { label: "Can answer in a fixed format" },
  fine_tunable: { label: "Can be trained further" },
  human_in_loop: { label: "Can wait for a person" },
  realtime: { label: "Works live" },
  natural_language: { label: "Takes plain instructions" },
  repo_access: { label: "Works on whole projects" },
  code_review: { label: "Reviews code" },
};

export const BASIC = ["functions", "tasks", "agent_type", "surfaces", "platform", "host", "pricing", "license_class", "os", "maintenance_status", "source"];

/** Option names that differ from the general label, per filter; "" applies to all of them. */
const VALUES: Record<string, Record<string, string>> = {
  pricing: { free: "Free", freemium: "Free to start", paid: "Paid", "usage-based": "Pay as you go" },
  license_class: {
    "open-source": "Yes, open source",
    "open-weight": "Partly, limits apply",
    "source-available": "Limited, code is public",
    proprietary: "No, owned by a company",
  },
  maintenance_status: { active: "Yes, actively", maintained: "Yes", unmaintained: "No longer updated", archived: "Closed by its maker" },
  information_status: {
    official: "Its maker",
    extracted: "Read automatically from the source",
    community: "The community",
    verified: "Checked by us",
    unverified: "Not checked yet",
  },
  functions: {
    stt: "Speech to text",
    tts: "Text to speech",
    ocr: "Read text in images",
    image: "Images",
    video: "Video",
    audio: "Sound and music",
    pdf: "PDFs",
    scraping: "Collect web pages",
    extraction: "Pull out information",
    "code-execution": "Run code",
  },
  tasks: {
    tts: "Text to speech",
    stt: "Speech to text",
    ocr: "Read text in images",
    "image-generation": "Create images",
    "video-generation": "Create video",
    vision: "Understand images",
    chat: "Chat",
    coding: "Write programs",
    reasoning: "Work things out step by step",
    embedding: "Search by meaning",
    reranking: "Sort search results",
  },
  hardware: { cpu: "Any computer", "nvidia-gpu": "NVIDIA graphics card", "amd-gpu": "AMD graphics card", "apple-silicon": "Newer Macs (M chips)", edge: "Phones and small devices" },
  deployment: { local: "Your computer", "self-hosted": "Your own server", cloud: "Online", hybrid: "Both" },
  availability: { hosted: "Online service", "open-weight": "Download it", research: "For research" },
  autonomy: { assistive: "Helps while you work", "semi-autonomous": "Checks in with you", autonomous: "Works alone" },
  complexity: { beginner: "Easy", intermediate: "Some experience", advanced: "Advanced" },
  trigger: { manual: "You start it", schedule: "At set times", webhook: "Another app", event: "When something happens", chat: "A chat message" },
  surfaces: { ide: "Code editor", terminal: "Command line", browser: "Web browser", cloud: "Online", desktop: "Desktop app" },
  auth: { none: "None", "api-key": "A key from the service", oauth: "Your account there", other: "Other" },
  access: { open: "Anyone", gated: "Ask first" },
};

/** The plain name of a filter option, or null to use the general one. */
export const plainValue = (key: string, value: string): string | null => VALUES[key]?.[value] ?? null;

/** Short facts for a card, where the question is not there to give them meaning. */
export const CARD_FACTS: Record<string, string> = {
  "open-source": "Open source",
  "open-weight": "Open model",
  "source-available": "Code is public",
  proprietary: "Company-owned",
  free: "Free",
  freemium: "Free to start",
  paid: "Paid",
  "usage-based": "Pay as you go",
};

/** Words that turn up around AI, for people who meet them for the first time. */
export const GLOSSARY: [string, string][] = [
  ["AI model", "The engine that does the thinking. Apps such as chat assistants are built on top of one."],
  ["AI agent", "A helper that can do several steps on its own, such as looking something up and then writing a summary."],
  ["App connector (MCP server)", "A small program that lets an AI assistant use another app, such as your calendar or your files."],
  ["Prompt", "The instruction or question you type to an AI."],
  ["Open source", "The code is public, and you may use, change and share it under its licence."],
  ["Open model (open weights)", "A model you can download and run yourself. Its licence may still limit what you do with it."],
  ["API", "A way for one program to use another. You need it only when you write or connect software."],
  ["GPU", "The graphics chip in a computer. Larger AI models need one with plenty of memory."],
  ["Token", "A piece of a word. Online AI services often count and charge by tokens."],
  ["Running locally", "The AI works on your own computer, so what you type stays there."],
  ["Hackathon", "An event where people build something in a few days, often with prizes."],
];
