import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "LearnLoop — 知识学习自测反馈",
  description: "自学手册 → 自测 → 报告 → 补考闭环",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>
        <div className="container">
          <nav>
            <Link href="/">学习单元</Link>
            <Link href="/units/new">新建</Link>
            <Link href="/profile">画像</Link>
          </nav>
          {children}
          <footer style={{ marginTop: "2rem", color: "var(--muted)", fontSize: "0.85rem" }}>
            LearnLoop v1.1 · 内容由 AI 生成，仅供参考
          </footer>
        </div>
      </body>
    </html>
  );
}
