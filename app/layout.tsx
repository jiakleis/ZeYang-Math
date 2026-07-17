import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "泽洋初中数学学习系统",
  description: "面向初中生的智能数学练习、错题复习与学习分析原型",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="zh-CN"><body>{children}</body></html>;
}
