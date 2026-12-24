"use client";

import { useEffect, useState, type ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  ArrowUpRight,
  FileText,
  GitBranch,
  Globe,
  Languages,
  Link2,
  QrCode,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
  Webhook,
} from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { cn } from "@/lib/utils";
import { BackgroundCubesGrid } from "@/components/ui/background-cubes-grid";

// Brand paths from simple-icons (CC0), viewBox 0 0 24 24.
const ICONS = {
  discord:
    "M20.317 4.3698a19.7913 19.7913 0 00-4.8851-1.5152.0741.0741 0 00-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 00-.0785-.037 19.7363 19.7363 0 00-4.8852 1.515.0699.0699 0 00-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 00.0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 00.0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 00-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 01-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 01.0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 01.0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 01-.0066.1276 12.2986 12.2986 0 01-1.873.8914.0766.0766 0 00-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 00.0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 00.0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 00-.0312-.0286zM8.02 15.3312c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9555-2.4189 2.157-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.9555 2.4189-2.1569 2.4189zm7.9748 0c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9554-2.4189 2.1569-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.946 2.4189-2.1568 2.4189Z",
  telegram:
    "M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z",
  whatsapp:
    "M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z",
  github:
    "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12",
  googlechat:
    "M1.637 0C.733 0 0 .733 0 1.637v16.5c0 .904.733 1.636 1.637 1.636h3.955v3.323c0 .804.97 1.207 1.539.638l3.963-3.96h11.27c.903 0 1.636-.733 1.636-1.637V5.592L18.408 0Zm3.955 5.592h12.816v8.59H8.455l-2.863 2.863Z",
  mattermost:
    "M12.081 0C7.048-.034 2.339 3.125.637 8.153c-2.125 6.276 1.24 13.086 7.516 15.21 6.276 2.125 13.086-1.24 15.21-7.516 1.727-5.1-.172-10.552-4.311-13.557l.126 2.547c2.065 2.282 2.88 5.512 1.852 8.549-1.534 4.532-6.594 6.915-11.3 5.321-4.708-1.593-7.28-6.559-5.745-11.092 1.031-3.046 3.655-5.121 6.694-5.67l1.642-1.94A4.87 4.87 0 0 0 12.08 0zm3.528 1.094a.284.284 0 0 0-.123.024l-.004.001a.33.33 0 0 0-.109.071c-.145.142-.657.828-.657.828L13.6 3.4l-1.3 1.585-2.232 2.776s-1.024 1.278-.798 2.851c.226 1.574 1.396 2.34 2.304 2.648.907.307 2.302.408 3.438-.704 1.135-1.112 1.098-2.75 1.098-2.75l-.087-3.56-.07-2.05-.047-1.775s.01-.856-.02-1.057a.33.33 0 0 0-.035-.107l-.006-.012-.007-.011a.277.277 0 0 0-.229-.14z",
};

type Glyph = keyof typeof ICONS | "webhook";
type Platform = { word: string; bg: string; fg: string; glyph: Glyph };

const platforms: Platform[] = [
  { word: "WhatsApp", bg: "#25D366", fg: "#fff", glyph: "whatsapp" },
  { word: "Telegram", bg: "#fff", fg: "#26A5E4", glyph: "telegram" },
];

const WHATSAPP_URL = "https://wa.me/14155238886?text=join%20equally-listen";
const TELEGRAM_URL = "https://t.me/vertoai_bot";
const GITHUB_URL = "https://github.com/Aaditya-jn/verto-ai";
const DEMO_VIDEO_URL = "https://www.youtube.com/watch?v=rgtEVu8cJOw&t=41s";

const EASE_OUT = [0.215, 0.61, 0.355, 1] as const;
const STAGGER = 0.09;
const START = 0.15;

const TONES = {
  dark: {
    heading: "text-white",
    body: "text-neutral-400",
    note: "text-neutral-500",
    pill: "bg-white/[0.08] text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.1)] backdrop-blur",
    primary: "bg-white text-[#111] shadow-[inset_0_-1px_0_rgba(0,0,0,0.08)] hover:bg-neutral-200",
    secondary: "text-white hover:bg-white/[0.08]",
  },
};

type HeroTone = keyof typeof TONES;
type Lang = "en" | "hi";

const COPY = {
  en: {
    nav: {
      qr: "QR Codes",
      howItWorks: "How it works",
      features: "Features",
      github: "GitHub",
    },
    hero: {
      titleBefore: "Fact-check forwards on ",
      titleBetween: " and ",
      titleAfter: " in seconds.",
      subtitle:
        "Verto AI verifies forwarded text, images, videos, and PDFs with live web corroboration — delivering bilingual verdicts in English, Hindi, Marathi, and Gujarati.",
      tryWhatsapp: "Try on WhatsApp",
      openTelegram: "Open in Telegram",
      scanQr: "Scan QR",
      note: "Open source (MIT) · Text, images, videos & PDFs",
    },
    connect: {
      eyebrow: "Connect in seconds",
      heading: "Scan to start fact-checking",
      subtitle:
        "Point your phone camera at either QR code or tap directly to open Verto AI on WhatsApp or Telegram.",
      whatsapp: {
        subtitle: "Twilio Sandbox · Primary channel",
        badge: "Recommended",
        preFills: "Pre-fills",
        to: "to",
        tapSend: "Tap send once to activate.",
        cta: "Open in WhatsApp",
      },
      telegram: {
        subtitle: "Direct Bot API · Instant start",
        redirects: "Redirects directly to",
        noCode: "— no sandbox join code required.",
        cta: "Open in Telegram",
      },
    },
    howItWorks: {
      eyebrow: "Workflow",
      heading: "From viral forward to verified answer",
      steps: [
        {
          step: "01",
          title: "Forward any claim",
          description:
            "Send suspicious text, images, videos, or PDFs directly to Verto AI on WhatsApp or Telegram.",
        },
        {
          step: "02",
          title: "Agentic verification",
          description:
            "A LangChain DeepAgent decomposes multi-claim messages and corroborates each claim via live Tavily search.",
        },
        {
          step: "03",
          title: "Bilingual verdict",
          description:
            "Receive a structured REAL, FAKE, or MISLEADING verdict with live-checked source links in your language.",
        },
      ],
    },
    features: {
      eyebrow: "Capabilities",
      heading: "Built for real-world forwards",
      explore: "Explore the codebase",
      items: [
        {
          icon: FileText,
          title: "Multimodal extraction",
          description:
            "Verifies text, images (Gemini Vision), videos (OpenCV frame sampling), and PDF documents (PyMuPDF).",
        },
        {
          icon: GitBranch,
          title: "Multi-claim decomposition",
          description:
            "Splits long forwarded messages into individual factual claims and checks each one independently.",
        },
        {
          icon: Sparkles,
          title: "Live web corroboration",
          description:
            "Powered by FastMCP and Tavily search & deep research to cross-check claims against current reporting.",
        },
        {
          icon: Link2,
          title: "Dead-link filtering",
          description:
            "Concurrently validates every cited URL before replying so you never receive broken or hallucinated links.",
        },
        {
          icon: TriangleAlert,
          title: "Domain-aware caution notes",
          description:
            "Detects high-risk categories (Political, Health, Communal, Disaster) and adds context advisories.",
        },
        {
          icon: Globe,
          title: "4 Indian languages",
          description:
            "Delivers side-by-side verdicts in English alongside Hindi, Marathi, or Gujarati.",
        },
      ],
    },
    footer: {
      builtBy: "Built by",
      author: "Aaditya Jain",
      githubRepo: "GitHub Repo",
      demoVideo: "Demo Video",
    },
  },
  hi: {
    nav: {
      qr: "QR कोड",
      howItWorks: "कैसे काम करता है",
      features: "विशेषताएं",
      github: "GitHub",
    },
    hero: {
      titleBefore: "",
      titleBetween: " और ",
      titleAfter: " पर फॉरवर्ड संदेशों की सेकंडों में तथ्य-जांच करें।",
      subtitle:
        "Verto AI फॉरवर्ड किए गए टेक्स्ट, इमेज, वीडियो और PDF की लाइव वेब प्रमाणों के साथ जांच करता है — और अंग्रेज़ी, हिंदी, मराठी व गुजराती में द्विभाषी निर्णय देता है।",
      tryWhatsapp: "WhatsApp पर आज़माएं",
      openTelegram: "Telegram में खोलें",
      scanQr: "QR स्कैन करें",
      note: "ओपन सोर्स (MIT) · टेक्स्ट, इमेज, वीडियो और PDF",
    },
    connect: {
      eyebrow: "सेकंडों में जुड़ें",
      heading: "तथ्य-जांच शुरू करने के लिए स्कैन करें",
      subtitle:
        "अपने फ़ोन का कैमरा किसी भी QR कोड पर ले जाएं या WhatsApp अथवा Telegram पर Verto AI खोलने के लिए सीधे टैप करें।",
      whatsapp: {
        subtitle: "Twilio सैंडबॉक्स · मुख्य माध्यम",
        badge: "अनुशंसित",
        preFills: "पहले से भरा संदेश:",
        to: "नंबर:",
        tapSend: "सक्रिय करने के लिए बस एक बार भेजें।",
        cta: "WhatsApp में खोलें",
      },
      telegram: {
        subtitle: "डायरेक्ट बॉट API · तुरंत शुरू करें",
        redirects: "सीधे",
        noCode: "पर ले जाता है — किसी सैंडबॉक्स कोड की आवश्यकता नहीं।",
        cta: "Telegram में खोलें",
      },
    },
    howItWorks: {
      eyebrow: "कार्यप्रणाली",
      heading: "वायरल फॉरवर्ड से प्रमाणित उत्तर तक",
      steps: [
        {
          step: "01",
          title: "कोई भी दावा फॉरवर्ड करें",
          description:
            "संदिग्ध टेक्स्ट, इमेज, वीडियो या PDF सीधे WhatsApp या Telegram पर Verto AI को भेजें।",
        },
        {
          step: "02",
          title: "एजेंटिक सत्यापन",
          description:
            "LangChain DeepAgent बहु-दावा संदेशों को अलग-अलग कर लाइव Tavily खोज से प्रत्येक दावे की पुष्टि करता है।",
        },
        {
          step: "03",
          title: "द्विभाषी निर्णय",
          description:
            "अपनी भाषा में लाइव-जांचे गए स्रोत लिंक के साथ स्पष्ट REAL, FAKE या MISLEADING निर्णय प्राप्त करें।",
        },
      ],
    },
    features: {
      eyebrow: "क्षमताएं",
      heading: "वास्तविक फॉरवर्ड संदेशों के लिए निर्मित",
      explore: "कोडबेस देखें",
      items: [
        {
          icon: FileText,
          title: "मल्टीमॉडल निष्कर्षण",
          description:
            "टेक्स्ट, इमेज (Gemini Vision), वीडियो (OpenCV फ्रेम सैंपलिंग) और PDF दस्तावेज़ों (PyMuPDF) की जांच करता है।",
        },
        {
          icon: GitBranch,
          title: "बहु-दावा विभाजन",
          description:
            "लंबे फॉरवर्ड संदेशों को अलग-अलग तथ्यात्मक दावों में बांटकर प्रत्येक की स्वतंत्र रूप से जांच करता है।",
        },
        {
          icon: Sparkles,
          title: "लाइव वेब पुष्टि",
          description:
            "ताज़ा खबरों के साथ दावों की पुष्टि के लिए FastMCP और Tavily सर्च व डीप रिसर्च द्वारा संचालित।",
        },
        {
          icon: Link2,
          title: "टूटे लिंक फ़िल्टरिंग",
          description:
            "उत्तर भेजने से पहले हर स्रोत URL की जांच करता है ताकि आपको कभी टूटे या गलत लिंक न मिलें।",
        },
        {
          icon: TriangleAlert,
          title: "विषय-आधारित चेतावनी नोट्स",
          description:
            "उच्च-जोखिम श्रेणियों (राजनीतिक, स्वास्थ्य, सांप्रदायिक, आपदा) की पहचान कर आवश्यक सावधानी नोट्स जोड़ता है।",
        },
        {
          icon: Globe,
          title: "4 भारतीय भाषाएं",
          description:
            "अंग्रेज़ी के साथ हिंदी, मराठी या गुजराती में समानांतर निर्णय प्रदान करता है।",
        },
      ],
    },
    footer: {
      builtBy: "निर्माता:",
      author: "आदित्य जैन",
      githubRepo: "GitHub रिपॉजिटरी",
      demoVideo: "डेमो वीडियो",
    },
  },
} as const;

function Icon({ name, className }: { name: Glyph; className?: string }) {
  if (name === "webhook") return <Webhook className={className} strokeWidth={2.25} />;
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden>
      <path d={ICONS[name]} />
    </svg>
  );
}

function InlinePill({ platform, delay, tone }: { platform: Platform; delay: number; tone: HeroTone }) {
  const reduceMotion = useReducedMotion();
  return (
    <motion.span
      initial={reduceMotion ? false : { opacity: 0, y: 8, filter: "blur(4px)" }}
      animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      transition={{ duration: 0.6, ease: EASE_OUT, delay }}
      className={cn(
        "mx-[0.06em] inline-flex translate-y-[-0.06em] items-center gap-[0.28em] rounded-full py-[0.08em] pr-[0.42em] pl-[0.1em] align-middle leading-none",
        TONES[tone].pill,
      )}
    >
      <span
        className="inline-flex size-[0.92em] items-center justify-center rounded-full shadow-[inset_0_0_0_1px_rgba(0,0,0,0.06)]"
        style={{ backgroundColor: platform.bg, color: platform.fg }}
      >
        <Icon name={platform.glyph} className="size-[0.5em]" />
      </span>
      {platform.word}
    </motion.span>
  );
}

function Navbar({ lang, onToggleLang }: { lang: Lang; onToggleLang: () => void }) {
  const copy = COPY[lang].nav;
  return (
    <header className="absolute inset-x-0 top-0 z-20">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
        <a
          href="#"
          className="inline-flex items-center gap-2.5 text-sm font-semibold tracking-tight text-white"
        >
          <span className="inline-flex size-8 items-center justify-center rounded-lg bg-white/[0.08] ring-1 ring-white/15 backdrop-blur">
            <ShieldCheck className="size-4 text-[#ff6a2b]" />
          </span>
          <span>Verto AI</span>
        </a>

        <nav className="hidden items-center gap-7 text-sm text-neutral-400 sm:flex">
          <a href="#connect" className="transition-colors hover:text-white">
            {copy.qr}
          </a>
          <a href="#how-it-works" className="transition-colors hover:text-white">
            {copy.howItWorks}
          </a>
          <a href="#features" className="transition-colors hover:text-white">
            {copy.features}
          </a>
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onToggleLang}
            aria-label={lang === "en" ? "Switch language to Hindi" : "Switch language to English"}
            aria-pressed={lang === "hi"}
            className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-full bg-white/[0.08] px-3 text-xs font-medium text-white ring-1 ring-white/10 backdrop-blur transition-colors hover:bg-white/[0.14]"
          >
            <Languages className="size-3.5 text-[#ff6a2b]" />
            <span className={lang === "en" ? "text-white" : "text-neutral-400"}>EN</span>
            <span className="text-neutral-600">/</span>
            <span className={lang === "hi" ? "text-white" : "text-neutral-400"}>हिंदी</span>
          </button>

          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-9 items-center gap-2 rounded-full bg-white/[0.08] px-3.5 text-xs font-medium text-white ring-1 ring-white/10 backdrop-blur transition-colors hover:bg-white/[0.14]"
          >
            <Icon name="github" className="size-3.5" />
            <span>{copy.github}</span>
          </a>
        </div>
      </div>
    </header>
  );
}

function HeroContent({ tone, lang }: { tone: HeroTone; lang: Lang }) {
  const reduceMotion = useReducedMotion();
  const t = TONES[tone];
  const copy = COPY[lang].hero;
  const [whatsapp, telegram] = platforms;

  const pill = (p: Platform, suffix = ""): ReactNode => (
    <span className="whitespace-nowrap">
      <InlinePill platform={p} tone={tone} delay={START + platforms.indexOf(p) * STAGGER} />
      {suffix}
    </span>
  );

  const fadeUp = (delay: number) => ({
    initial: reduceMotion ? false : { opacity: 0, y: 10 },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.7, ease: EASE_OUT, delay },
  });

  return (
    <div className="pointer-events-none mx-auto flex max-w-[1080px] flex-col items-center text-center antialiased">
      <h1
        className={cn(
          "max-w-[24ch] text-[clamp(32px,4.6vw,58px)] leading-[1.32] font-medium tracking-[-0.03em] text-balance",
          t.heading,
        )}
      >
        {copy.titleBefore}
        {pill(whatsapp)}
        {copy.titleBetween}
        {pill(telegram)}
        {copy.titleAfter}
      </h1>

      <motion.p
        {...fadeUp(0.7)}
        className={cn("mt-8 max-w-[600px] text-[clamp(17px,1.5vw,19px)] leading-[1.6] text-pretty", t.body)}
      >
        {copy.subtitle}
      </motion.p>

      <motion.div
        {...fadeUp(0.8)}
        className="pointer-events-auto mt-9 flex flex-wrap items-center justify-center gap-3"
      >
        <a
          href={WHATSAPP_URL}
          target="_blank"
          rel="noopener noreferrer"
          className={cn(
            "inline-flex h-11 items-center gap-2 rounded-full px-5 text-[15px] font-medium transition-colors",
            t.primary,
          )}
        >
          <Icon name="whatsapp" className="size-4 text-[#25D366]" />
          {copy.tryWhatsapp}
        </a>
        <a
          href={TELEGRAM_URL}
          target="_blank"
          rel="noopener noreferrer"
          className={cn(
            "inline-flex h-11 items-center gap-2 rounded-full bg-white/[0.08] px-5 text-[15px] font-medium ring-1 ring-white/10 backdrop-blur transition-colors hover:bg-white/[0.14]",
            t.secondary,
          )}
        >
          <Icon name="telegram" className="size-4 text-[#26A5E4]" />
          {copy.openTelegram}
        </a>
        <a
          href="#connect"
          className={cn(
            "inline-flex h-11 items-center gap-2 rounded-full px-4 text-[15px] font-medium transition-colors",
            t.secondary,
          )}
        >
          <QrCode className="size-4 text-neutral-400" />
          {copy.scanQr}
        </a>
      </motion.div>

      <motion.p {...fadeUp(0.9)} className={cn("mt-4 text-[13px]", t.note)}>
        {copy.note}
      </motion.p>
    </div>
  );
}

function QrScannerBox({ value, accent }: { value: string; accent: string }) {
  const reduceMotion = useReducedMotion();
  return (
    <div className="my-7 flex justify-center">
      <div className="relative overflow-hidden rounded-2xl bg-white p-4 shadow-lg">
        <QRCodeSVG
          value={value}
          size={176}
          bgColor="#ffffff"
          fgColor="#0b0b0d"
          level="M"
        />
        {!reduceMotion && (
          <motion.div
            aria-hidden
            className="pointer-events-none absolute inset-x-3 top-3 h-0.5 rounded-full"
            style={{
              backgroundColor: accent,
              boxShadow: `0 0 10px 2px ${accent}`,
            }}
            initial={{ y: 0, opacity: 0.85 }}
            animate={{ y: 184 }}
            transition={{
              duration: 2.2,
              repeat: Infinity,
              repeatType: "reverse",
              ease: "easeInOut",
            }}
          />
        )}
      </div>
    </div>
  );
}

function ConnectSection({ lang }: { lang: Lang }) {
  const copy = COPY[lang].connect;
  return (
    <section id="connect" className="mx-auto max-w-5xl px-5 py-24 sm:px-8">
      <div className="mx-auto max-w-2xl text-center">
        <p className="text-xs font-semibold tracking-widest text-[#ff6a2b] uppercase">
          {copy.eyebrow}
        </p>
        <h2 className="mt-3 text-3xl font-medium tracking-tight text-white sm:text-4xl">
          {copy.heading}
        </h2>
        <p className="mt-4 text-base text-neutral-400">{copy.subtitle}</p>
      </div>

      <div className="mt-12 grid gap-6 md:grid-cols-2">
        {/* WhatsApp Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-white/10 bg-white/[0.03] p-6 sm:p-8">
          <div>
            <div className="flex items-center justify-between gap-3">
              <div className="inline-flex items-center gap-2.5">
                <span className="inline-flex size-9 items-center justify-center rounded-full bg-[#25D366]/15 text-[#25D366]">
                  <Icon name="whatsapp" className="size-4" />
                </span>
                <div>
                  <h3 className="text-lg font-medium text-white">WhatsApp</h3>
                  <p className="text-xs text-neutral-400">{copy.whatsapp.subtitle}</p>
                </div>
              </div>
              <span className="rounded-full bg-[#25D366]/15 px-2.5 py-1 text-[11px] font-medium text-[#25D366]">
                {copy.whatsapp.badge}
              </span>
            </div>

            <QrScannerBox value={WHATSAPP_URL} accent="#25D366" />

            <p className="text-center text-sm text-neutral-400">
              {copy.whatsapp.preFills}{" "}
              <code className="rounded bg-white/10 px-1.5 py-0.5 text-xs text-white">join equally-listen</code>{" "}
              {copy.whatsapp.to} <span className="text-neutral-200">+1 (415) 523-8886</span>. {copy.whatsapp.tapSend}
            </p>
          </div>

          <a
            href={WHATSAPP_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-6 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-white text-sm font-medium text-[#111] transition-colors hover:bg-neutral-200"
          >
            {copy.whatsapp.cta}
            <ArrowUpRight className="size-4" />
          </a>
        </div>

        {/* Telegram Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-white/10 bg-white/[0.03] p-6 sm:p-8">
          <div>
            <div className="flex items-center justify-between gap-3">
              <div className="inline-flex items-center gap-2.5">
                <span className="inline-flex size-9 items-center justify-center rounded-full bg-[#26A5E4]/15 text-[#26A5E4]">
                  <Icon name="telegram" className="size-4" />
                </span>
                <div>
                  <h3 className="text-lg font-medium text-white">Telegram</h3>
                  <p className="text-xs text-neutral-400">{copy.telegram.subtitle}</p>
                </div>
              </div>
              <span className="rounded-full bg-white/[0.08] px-2.5 py-1 text-[11px] font-medium text-neutral-300">
                @vertoai_bot
              </span>
            </div>

            <QrScannerBox value={TELEGRAM_URL} accent="#26A5E4" />

            <p className="text-center text-sm text-neutral-400">
              {copy.telegram.redirects} <span className="text-neutral-200">@vertoai_bot</span> {copy.telegram.noCode}
            </p>
          </div>

          <a
            href={TELEGRAM_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-6 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-white/[0.08] text-sm font-medium text-white ring-1 ring-white/10 transition-colors hover:bg-white/[0.14]"
          >
            {copy.telegram.cta}
            <ArrowUpRight className="size-4" />
          </a>
        </div>
      </div>
    </section>
  );
}

function HowItWorksSection({ lang }: { lang: Lang }) {
  const copy = COPY[lang].howItWorks;
  return (
    <section id="how-it-works" className="border-t border-white/10">
      <div className="mx-auto max-w-5xl px-5 py-24 sm:px-8">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold tracking-widest text-[#ff6a2b] uppercase">
            {copy.eyebrow}
          </p>
          <h2 className="mt-3 text-3xl font-medium tracking-tight text-white sm:text-4xl">
            {copy.heading}
          </h2>
        </div>

        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {copy.steps.map((item) => (
            <div
              key={item.step}
              className="rounded-2xl border border-white/10 bg-white/[0.02] p-6"
            >
              <span className="font-mono text-xs text-[#ff6a2b]">{item.step}</span>
              <h3 className="mt-3 text-lg font-medium text-white">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-neutral-400">{item.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function FeaturesSection({ lang }: { lang: Lang }) {
  const copy = COPY[lang].features;
  return (
    <section id="features" className="border-t border-white/10">
      <div className="mx-auto max-w-5xl px-5 py-24 sm:px-8">
        <div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-end">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold tracking-widest text-[#ff6a2b] uppercase">
              {copy.eyebrow}
            </p>
            <h2 className="mt-3 text-3xl font-medium tracking-tight text-white sm:text-4xl">
              {copy.heading}
            </h2>
          </div>

          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-10 shrink-0 items-center gap-2 rounded-full bg-white/[0.08] px-4 text-sm font-medium text-white ring-1 ring-white/10 transition-colors hover:bg-white/[0.14]"
          >
            <Icon name="github" className="size-4" />
            {copy.explore}
            <ArrowUpRight className="size-3.5 text-neutral-400" />
          </a>
        </div>

        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {copy.items.map(({ icon: FeatureIcon, title, description }) => (
            <div
              key={title}
              className="rounded-2xl border border-white/10 bg-white/[0.02] p-6"
            >
              <span className="inline-flex size-9 items-center justify-center rounded-lg bg-white/[0.06] text-[#ff6a2b] ring-1 ring-white/10">
                <FeatureIcon className="size-4" />
              </span>
              <h3 className="mt-4 text-base font-medium text-white">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-neutral-400">{description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Footer({ lang }: { lang: Lang }) {
  const copy = COPY[lang].footer;
  return (
    <footer className="border-t border-white/10">
      <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-4 px-5 py-10 text-sm text-neutral-500 sm:flex-row sm:px-8">
        <div className="flex flex-wrap items-center gap-2.5 text-neutral-300">
          <ShieldCheck className="size-4 text-[#ff6a2b]" />
          <span className="font-medium text-white">Verto AI</span>
          <span className="text-neutral-600">·</span>
          <span className="text-xs text-neutral-400">
            {copy.builtBy} <span className="text-neutral-200">{copy.author}</span>
          </span>
          <span className="text-neutral-600">·</span>
          <a
            href="https://aadityajain.vercel.app"
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs text-neutral-400 underline decoration-white/20 underline-offset-4 transition-colors hover:text-white hover:decoration-white/60"
          >
            aadityajain.vercel.app
          </a>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-6 text-xs text-neutral-400">
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 transition-colors hover:text-white"
          >
            <Icon name="github" className="size-3.5" />
            {copy.githubRepo}
          </a>
          <a
            href={DEMO_VIDEO_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="transition-colors hover:text-white"
          >
            {copy.demoVideo}
          </a>
          <a
            href={WHATSAPP_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="transition-colors hover:text-white"
          >
            WhatsApp
          </a>
          <a
            href={TELEGRAM_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="transition-colors hover:text-white"
          >
            Telegram
          </a>
        </div>
      </div>
    </footer>
  );
}

export function BackgroundCubesGridPerspectiveDemo() {
  const [lang, setLang] = useState<Lang>("en");

  useEffect(() => {
    const saved = window.localStorage.getItem("verto_lang");
    if (saved === "en" || saved === "hi") {
      setLang(saved);
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    window.localStorage.setItem("verto_lang", lang);
  }, [lang]);

  const toggleLang = () => setLang((prev) => (prev === "en" ? "hi" : "en"));

  return (
    <div className="min-h-screen bg-[#0b0b0d] text-white">
      <div className="relative isolate flex min-h-screen w-full items-center justify-center overflow-hidden px-5 py-24 sm:px-8">
        <Navbar lang={lang} onToggleLang={toggleLang} />
        <BackgroundCubesGrid variant="perspective" className="-z-10" />
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(ellipse_55%_45%_at_50%_45%,rgba(11,11,13,0.8),transparent)]"
        />
        <HeroContent tone="dark" lang={lang} />
      </div>

      <ConnectSection lang={lang} />
      <HowItWorksSection lang={lang} />
      <FeaturesSection lang={lang} />
      <Footer lang={lang} />
    </div>
  );
}

export default BackgroundCubesGridPerspectiveDemo;
