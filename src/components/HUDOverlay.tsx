import { useRef, useEffect, useState } from "react";
import { motion, useScroll, useTransform } from "framer-motion";

interface PhaseData {
    title: string;
    subtext: string;
    range: [number, number];
}

const phases: PhaseData[] = [
    { title: "RAW INPUT", subtext: "Streaming Unstructured Data", range: [0, 0.25] },
    { title: "NETWORK FORMING", subtext: "Pattern Recognition in Motion", range: [0.25, 0.5] },
    { title: "DEPLOYING TO CLOUD", subtext: "Containerized. Scalable. Secure.", range: [0.5, 0.75] },
    { title: "INTELLIGENCE LIVE", subtext: "Production-Grade AI System", range: [0.75, 1.0] },
];

interface HUDProps {
    scrollContainerRef: React.RefObject<HTMLDivElement>;
    onProgressChange: (v: number) => void;
}

export default function HUDOverlay({ scrollContainerRef, onProgressChange }: HUDProps) {
    const { scrollYProgress } = useScroll({
        target: scrollContainerRef,
        offset: ["start start", "end end"],
    });

    useEffect(() => {
        const unsub = scrollYProgress.on("change", onProgressChange);
        return unsub;
    }, [scrollYProgress, onProgressChange]);

    const progressWidth = useTransform(scrollYProgress, [0, 1], ["0%", "100%"]);

    return (
        <div style={{ position: "fixed", inset: 0, pointerEvents: "none", zIndex: 20 }}>
            {phases.map((phase) => (
                <PhaseText key={phase.title} phase={phase} scrollYProgress={scrollYProgress} />
            ))}

            {/* Progress bar */}
            <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 2, background: "#1f1f1f" }}>
                <motion.div style={{ height: "100%", background: "#0f62fe", width: progressWidth }} />
            </div>

            {/* Phase dots */}
            <div style={{ position: "absolute", right: 32, top: "50%", transform: "translateY(-50%)", display: "flex", flexDirection: "column", gap: 12 }}>
                {phases.map((phase, i) => (
                    <PhaseDot key={phase.title} index={i} scrollYProgress={scrollYProgress} />
                ))}
            </div>

            {/* Frame counter */}
            <motion.div
                style={{
                    position: "absolute", top: 64, right: 32,
                    fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: "0.1em", color: "#555",
                }}
            >
                {useTransform(scrollYProgress, (v) => `${String(Math.floor(v * 100)).padStart(3, "0")} / 100`)}
            </motion.div>
        </div>
    );
}

function PhaseText({ phase, scrollYProgress }: { phase: PhaseData; scrollYProgress: any }) {
    const [start, end] = phase.range;
    const d = end - start;
    const opacity = useTransform(scrollYProgress, [start, start + d * 0.08, end - d * 0.12, end], [0, 1, 1, 0]);
    const y = useTransform(scrollYProgress, [start, start + d * 0.08, end - d * 0.12, end], [14, 0, 0, -8]);

    return (
        <motion.div style={{ position: "absolute", bottom: 56, left: 40, opacity, y }}>
            <h2 style={{ fontFamily: "'Orbitron', monospace", fontSize: 14, letterSpacing: "0.3em", fontWeight: 600, color: "#f0f0f0", margin: 0 }}>
                {phase.title}
            </h2>
            <p style={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 12, letterSpacing: "0.1em", color: "#888", marginTop: 4 }}>
                {phase.subtext}
            </p>
        </motion.div>
    );
}

function PhaseDot({ index, scrollYProgress }: { index: number; scrollYProgress: any }) {
    const [active, setActive] = useState(false);

    useEffect(() => {
        const unsub = scrollYProgress.on("change", (v: number) => {
            const pi = v < 0.25 ? 0 : v < 0.5 ? 1 : v < 0.75 ? 2 : 3;
            setActive(pi === index);
        });
        return unsub;
    }, [scrollYProgress, index]);

    return (
        <div style={{
            width: 6, height: 6, borderRadius: "50%",
            backgroundColor: active ? "#0f62fe" : "#333",
            transition: "background-color 0.3s",
        }} />
    );
}
