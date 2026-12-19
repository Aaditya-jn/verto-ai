// Configure your Verto AI bot endpoints here
const VERTO_CONFIG = {
    // Twilio WhatsApp Sandbox number (digits only, with country code)
    whatsappNumber: "14155238886",
    // Pre-filled sandbox join message (written in chat box, user taps Send)
    whatsappPrefill: "join equally-listen",
    // Telegram bot username (without @)
    telegramBotUsername: "vertoai_bot"
};

function buildWhatsAppUrl(number, prefillText) {
    const cleanNumber = number.replace(/[^\d]/g, "");
    const encodedText = encodeURIComponent(prefillText);
    return `https://wa.me/${cleanNumber}?text=${encodedText}`;
}

function buildTelegramUrl(username) {
    const cleanUsername = username.replace(/^@/, "").trim();
    return `https://t.me/${cleanUsername}`;
}

function renderQrCode(containerId, url, size) {
    const container = document.getElementById(containerId);
    if (!container || typeof QRCode === "undefined") {
        return;
    }

    container.innerHTML = "";
    new QRCode(container, {
        text: url,
        width: size,
        height: size,
        colorDark: "#111111",
        colorLight: "#ffffff",
        correctLevel: QRCode.CorrectLevel.M
    });
}

document.addEventListener("DOMContentLoaded", () => {
    const whatsappUrl = buildWhatsAppUrl(
        VERTO_CONFIG.whatsappNumber,
        VERTO_CONFIG.whatsappPrefill
    );
    const telegramUrl = buildTelegramUrl(VERTO_CONFIG.telegramBotUsername);

    // Wire clickable redirect links
    const heroWhatsappCta = document.getElementById("hero-whatsapp-cta");
    const whatsappLink = document.getElementById("whatsapp-link");
    const telegramLink = document.getElementById("telegram-link");
    const telegramHandleNote = document.getElementById("telegram-handle-note");

    if (heroWhatsappCta) heroWhatsappCta.href = whatsappUrl;
    if (whatsappLink) whatsappLink.href = whatsappUrl;
    if (telegramLink) telegramLink.href = telegramUrl;
    if (telegramHandleNote) {
        const cleanUser = VERTO_CONFIG.telegramBotUsername.replace(/^@/, "");
        telegramHandleNote.innerHTML = `Redirects directly to <strong>@${cleanUser}</strong> on Telegram.`;
    }

    // Generate equal-sized scannable QR codes matching the direct links
    renderQrCode("whatsapp-qr", whatsappUrl, 168);
    renderQrCode("telegram-qr", telegramUrl, 168);

    // Scroll reveal for workflow steps
    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = "1";
                    entry.target.style.transform = "translateY(0)";
                }
            });
        },
        { threshold: 0.15 }
    );

    document.querySelectorAll(".step-card").forEach((card) => {
        card.style.opacity = "0";
        card.style.transform = "translateY(18px)";
        card.style.transition = "opacity 0.5s ease-out, transform 0.5s ease-out";
        observer.observe(card);
    });
});
