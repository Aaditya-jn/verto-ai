import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Verto AI — Multilingual Fact-Checking for WhatsApp & Telegram",
  description:
    "Verto AI verifies forwarded text, images, videos, and PDFs on WhatsApp and Telegram with live web corroboration and bilingual verdicts.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="scroll-smooth">
      <body className={`${inter.className} bg-[#0b0b0d] text-white antialiased`}>
        {children}
      </body>
    </html>
  );
}
