import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Maple Court AI Workforce",
  description: "Three AI agents that run leasing, maintenance and unit turns at a fictional apartment community.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full">{children}</body>
    </html>
  );
}