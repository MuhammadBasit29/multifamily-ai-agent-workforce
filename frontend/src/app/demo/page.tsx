import type { Metadata } from "next";
import { Suspense } from "react";

import { DemoApp } from "@/components/DemoApp";

export const metadata: Metadata = { title: "Live demo · Maple Court AI Workforce" };

// DemoApp reads ?view= from the URL, which Next.js requires inside a Suspense boundary.
export default function DemoPage() {
  return (
    <Suspense>
      <DemoApp />
    </Suspense>
  );
}