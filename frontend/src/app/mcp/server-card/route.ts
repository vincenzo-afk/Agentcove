import { CARD, facts, serverCard } from "@/lib/discovery";

export const revalidate = 86400;
export const GET = () => facts(serverCard(), CARD);
