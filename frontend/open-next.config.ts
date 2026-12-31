import { defineCloudflareConfig } from "@opennextjs/cloudflare";
import builtAhead from "@opennextjs/cloudflare/overrides/incremental-cache/static-assets-incremental-cache";

// Pages that are the same for everybody are made while building and served as files; .github/workflows/cloudflare.yml
// builds again several times a day. The stores that could renew them online allow few writes for free or ask for a card.
export default defineCloudflareConfig({ incrementalCache: builtAhead, enableCacheInterception: true });
