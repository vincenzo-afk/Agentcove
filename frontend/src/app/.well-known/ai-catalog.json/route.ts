import { aiCatalog, CATALOG, facts } from "@/lib/discovery";

export const revalidate = 86400;
export const GET = () => facts(aiCatalog(), CATALOG);
