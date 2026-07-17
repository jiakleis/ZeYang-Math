import LearningApp from "./LearningApp";
import type { PageKey } from "./types";

const validPages: PageKey[] = ["home", "practice", "quiz", "result", "weak", "errors", "data", "settings"];

export default async function Page({ searchParams }: { searchParams: Promise<{ page?: string }> }) {
  const { page } = await searchParams;
  const initialPage = validPages.includes(page as PageKey) ? page as PageKey : "home";
  return <LearningApp initialPage={initialPage} />;
}
