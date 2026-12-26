import type { Metadata } from "next";
import { ArenaTabs } from "@/components/arena/Bits";
import { Evaluate } from "@/components/arena/Evaluate";

export const metadata: Metadata = {
  title: "Score AI answers — InterAgent Protocol",
  description: "Bring the answers your models gave and see which model was right how often. Scored in your browser; nothing is uploaded.",
  alternates: { canonical: "/arena/evaluate" },
};

export default function EvaluatePage() {
  return (
    <div className="s-page">
      <section className="s-page-head">
        <span className="s-eyebrow">Score</span>
        <h1>Test on your own questions.</h1>
        <p className="s-lead">Ask several models the same questions, put their answers in a table and drop it here. You will see who was right most often. Everything happens in your browser: nothing is uploaded and no AI is asked.</p>
      </section>
      <ArenaTabs here="/arena/evaluate" />
      <Evaluate />
    </div>
  );
}
