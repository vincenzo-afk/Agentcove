import NextLink from "next/link";
import type { ComponentProps } from "react";

/**
 * A link that asks for nothing until it is pointed at (Living.tsx does that). Next.js would fetch every page whose link is
 * in view: some fifty for one visit, mostly for nothing, from a small server.
 */
export default function Link(props: ComponentProps<typeof NextLink>) {
  return <NextLink prefetch={false} {...props} />;
}
