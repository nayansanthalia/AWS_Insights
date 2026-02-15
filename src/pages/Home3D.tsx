import { useRef } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import SceneCanvas from "@/components/SceneCanvas";
import HowItWorks from "@/components/HowItWorks";
import Features from "@/components/Features";
import AnalyzerSection from "@/components/AnalyzerSection";
import Footer from "@/components/Footer";

/* ═══════════════════════════════════════════
   ANIMATION VARIANTS
   ═══════════════════════════════════════════ */
const fadeUp = {
    hidden: { opacity: 0, y: 40 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.7, ease: [0.25, 0.1, 0.25, 1.0] as const } },
};

const fadeIn = {
    hidden: { opacity: 0 },
    visible: { opacity: 1, transition: { duration: 0.6, ease: [0.25, 0.1, 0.25, 1.0] as const } },
};

const stagger = {
    visible: { transition: { staggerChildren: 0.12 } },
};

/* ═══════════════════════════════════════════
   MAIN PAGE
   ═══════════════════════════════════════════ */
export default function Home3D() {
    const analyzerRef = useRef<HTMLDivElement>(null);

    const scrollToAnalyzer = () => {
        analyzerRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    return (
        <div style={{ background: "#050505", color: "#e8e8e8", minHeight: "100vh" }}>

            {/* ── Fixed 3D Background (right side) ── */}
            <div
                style={{
                    position: "fixed",
                    top: 0,
                    right: 0,
                    width: "55%",
                    height: "100vh",
                    zIndex: 0,
                    opacity: 0.7,
                    maskImage: "linear-gradient(to left, rgba(0,0,0,0.6) 0%, rgba(0,0,0,0) 100%)",
                    WebkitMaskImage: "linear-gradient(to left, rgba(0,0,0,0.6) 0%, rgba(0,0,0,0) 100%)",
                }}
            >
                <SceneCanvas />
            </div>

            {/* ── Navbar ── */}
            <nav
                style={{
                    position: "fixed",
                    top: 0,
                    left: 0,
                    right: 0,
                    zIndex: 100,
                    height: 60,
                    background: "rgba(5,5,5,0.85)",
                    backdropFilter: "blur(12px)",
                    borderBottom: "1px solid rgba(255,255,255,0.04)",
                }}
            >
                <div
                    style={{
                        maxWidth: 1200,
                        margin: "0 auto",
                        padding: "0 40px",
                        height: "100%",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                    }}
                >
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <div
                            style={{
                                width: 7,
                                height: 7,
                                borderRadius: "50%",
                                background: "#FF9900",
                                boxShadow: "0 0 8px rgba(255,153,0,0.4)",
                            }}
                        />
                        <span
                            style={{
                                fontFamily: "'Orbitron', sans-serif",
                                fontSize: 12,
                                fontWeight: 600,
                                letterSpacing: "0.14em",
                                color: "#ccc",
                            }}
                        >
                            AWS INSIGHT ADVISOR
                        </span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 32 }}>
                        {["Overview", "Analyzer", "Features"].map((label) => (
                            <a
                                key={label}
                                href={`#${label.toLowerCase()}`}
                                style={{
                                    fontFamily: "'Inter', sans-serif",
                                    fontSize: 12,
                                    letterSpacing: "0.05em",
                                    color: "#666",
                                    textDecoration: "none",
                                    transition: "color 0.3s",
                                }}
                                onMouseEnter={(e) => (e.currentTarget.style.color = "#FF9900")}
                                onMouseLeave={(e) => (e.currentTarget.style.color = "#666")}
                            >
                                {label}
                            </a>
                        ))}
                    </div>
                </div>
            </nav>

            {/* ── Content Sections ── */}
            <main style={{ position: "relative", zIndex: 1 }}>

                {/* ═══ HERO SECTION ═══ */}
                <section
                    style={{
                        minHeight: "100vh",
                        display: "flex",
                        alignItems: "center",
                        padding: "0 40px",
                    }}
                >
                    <motion.div
                        initial="hidden"
                        animate="visible"
                        variants={stagger}
                        style={{ maxWidth: 600, paddingTop: 80 }}
                    >
                        {/* Badge */}
                        <motion.div
                            variants={fadeUp}
                            style={{
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 8,
                                padding: "6px 16px",
                                borderRadius: 20,
                                border: "1px solid rgba(255,153,0,0.15)",
                                background: "rgba(255,153,0,0.04)",
                                marginBottom: 28,
                            }}
                        >
                            <div
                                style={{
                                    width: 5,
                                    height: 5,
                                    borderRadius: "50%",
                                    background: "#FF9900",
                                }}
                            />
                            <span
                                style={{
                                    fontFamily: "'Inter', sans-serif",
                                    fontSize: 11,
                                    letterSpacing: "0.06em",
                                    color: "#888",
                                }}
                            >
                                AI-Powered Cloud Advisory
                            </span>
                        </motion.div>

                        {/* Heading */}
                        <motion.h1
                            variants={fadeUp}
                            style={{
                                fontFamily: "'Orbitron', sans-serif",
                                fontSize: "clamp(28px, 4vw, 48px)",
                                fontWeight: 700,
                                lineHeight: 1.2,
                                color: "#e8e8e8",
                                margin: "0 0 20px 0",
                                letterSpacing: "-0.01em",
                            }}
                        >
                            Find the Right{" "}
                            <span style={{ color: "#FF9900" }}>AWS Services</span>
                            {" "}for Your Project
                        </motion.h1>

                        {/* Subtitle */}
                        <motion.p
                            variants={fadeUp}
                            style={{
                                fontFamily: "'Inter', sans-serif",
                                fontSize: 16,
                                lineHeight: 1.7,
                                color: "#777",
                                margin: "0 0 36px 0",
                                maxWidth: 480,
                            }}
                        >
                            Stop guessing. Get personalized architecture recommendations
                            based on your project requirements, budget, and scale.
                        </motion.p>

                        {/* CTA */}
                        <motion.div variants={fadeUp} style={{ display: "flex", gap: 16 }}>
                            <Link
                                to="/chat"
                                style={{
                                    fontFamily: "'Inter', sans-serif",
                                    fontSize: 13,
                                    fontWeight: 600,
                                    letterSpacing: "0.04em",
                                    padding: "12px 28px",
                                    background: "#FF9900",
                                    color: "#050505",
                                    border: "none",
                                    borderRadius: 6,
                                    cursor: "pointer",
                                    textDecoration: "none",
                                    transition: "all 0.3s",
                                }}
                                onMouseEnter={(e) => {
                                    e.currentTarget.style.background = "#FFaa22";
                                    e.currentTarget.style.boxShadow = "0 0 20px rgba(255,153,0,0.3)";
                                }}
                                onMouseLeave={(e) => {
                                    e.currentTarget.style.background = "#FF9900";
                                    e.currentTarget.style.boxShadow = "none";
                                }}
                            >
                                Start Chat Analysis →
                            </Link>
                            <a
                                href="#overview"
                                style={{
                                    fontFamily: "'Inter', sans-serif",
                                    fontSize: 13,
                                    fontWeight: 500,
                                    letterSpacing: "0.04em",
                                    padding: "12px 24px",
                                    background: "transparent",
                                    color: "#888",
                                    border: "1px solid rgba(255,255,255,0.08)",
                                    borderRadius: 6,
                                    cursor: "pointer",
                                    textDecoration: "none",
                                    transition: "all 0.3s",
                                    display: "inline-flex",
                                    alignItems: "center",
                                }}
                                onMouseEnter={(e) => {
                                    e.currentTarget.style.borderColor = "rgba(255,153,0,0.3)";
                                    e.currentTarget.style.color = "#bbb";
                                }}
                                onMouseLeave={(e) => {
                                    e.currentTarget.style.borderColor = "rgba(255,255,255,0.08)";
                                    e.currentTarget.style.color = "#888";
                                }}
                            >
                                Learn More
                            </a>
                        </motion.div>

                        {/* Stat pills */}
                        <motion.div
                            variants={fadeUp}
                            style={{
                                display: "flex",
                                gap: 24,
                                marginTop: 48,
                            }}
                        >
                            {[
                                { label: "Free Tier Optimized", icon: "⚡" },
                                { label: "Best Practices", icon: "🛡" },
                                { label: "Smart Analysis", icon: "✦" },
                            ].map((pill) => (
                                <div
                                    key={pill.label}
                                    style={{
                                        display: "flex",
                                        alignItems: "center",
                                        gap: 6,
                                        fontFamily: "'Inter', sans-serif",
                                        fontSize: 11,
                                        color: "#555",
                                        letterSpacing: "0.03em",
                                    }}
                                >
                                    <span style={{ fontSize: 13 }}>{pill.icon}</span>
                                    {pill.label}
                                </div>
                            ))}
                        </motion.div>
                    </motion.div>
                </section>

                {/* ═══ OVERVIEW SECTION (How It Works) ═══ */}
                <motion.section
                    id="overview"
                    initial="hidden"
                    whileInView="visible"
                    viewport={{ once: true, amount: 0.2 }}
                    variants={fadeIn}
                    style={{
                        minHeight: "100vh",
                        display: "flex",
                        alignItems: "center",
                        padding: "80px 0",
                    }}
                >
                    <HowItWorks />
                </motion.section>

                {/* ═══ ANALYZER SECTION ═══ */}
                <motion.section
                    id="analyzer"
                    ref={analyzerRef}
                    initial="hidden"
                    whileInView="visible"
                    viewport={{ once: true, amount: 0.15 }}
                    variants={fadeIn}
                    style={{
                        minHeight: "100vh",
                        display: "flex",
                        alignItems: "center",
                        padding: "80px 0",
                    }}
                >
                    <div style={{ width: "100%" }}>
                        <AnalyzerSection />
                    </div>
                </motion.section>

                {/* ═══ FEATURES SECTION ═══ */}
                <motion.section
                    id="features"
                    initial="hidden"
                    whileInView="visible"
                    viewport={{ once: true, amount: 0.2 }}
                    variants={fadeIn}
                    style={{
                        minHeight: "100vh",
                        display: "flex",
                        alignItems: "center",
                        padding: "80px 0",
                    }}
                >
                    <Features />
                </motion.section>

                {/* ═══ FOOTER ═══ */}
                <Footer />
            </main>

            {/* ── Global Styles ── */}
            <style>{`
        html { scroll-behavior: smooth; }
        * { scrollbar-width: thin; scrollbar-color: #1a1a1a #050505; }
      `}</style>
        </div>
    );
}
