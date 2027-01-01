import { facts, openapi } from "@/lib/discovery";

export const revalidate = 86400;
export const GET = () => facts(openapi());
