import LearningApp from "../LearningApp";
import type { PageKey } from "../types";

const validPages: PageKey[] = ["practice", "quiz", "result", "weak", "errors", "data", "settings"];

export default async function SectionPage({ params }: { params: Promise<{ section: string }> }) {
  const { section } = await params;
  const initialPage = validPages.includes(section as PageKey) ? section as PageKey : "home";
  return <LearningApp initialPage={initialPage} />;
}
