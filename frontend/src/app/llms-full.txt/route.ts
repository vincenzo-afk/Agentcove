import { getCategories } from "@/lib/catalogue";
import { llmsFull, text } from "@/lib/discovery";

export const revalidate = 86400;
export async function GET() {
  return text(llmsFull((await getCategories())?.categories ?? []));
}
