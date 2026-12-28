import { llms, text } from "@/lib/discovery";

export const revalidate = 86400;
export const GET = () => text(llms());
