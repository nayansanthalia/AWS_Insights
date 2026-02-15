import { useRef, useMemo, useState } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { Billboard, Instance, Instances } from "@react-three/drei";

/* ═══════════════════════════════════════════
   CONFIG
   ═══════════════════════════════════════════ */
const NODE_COUNT = 32;
const CONNECTION_DIST = 3.8;
const GRID_COLOR = new THREE.Color("#1e293b");
const GLOW_COLOR = new THREE.Color("#0ea5e9");
const PULSE_COLOR = new THREE.Color("#ff9900");

// Bounding box for the "right side"
// Camera at z=8. Visible x range ~[-6, 6].
// We want right side: x range [0.5, 6]. Moved left to fill the void.
const BOUNDS = {
    xMin: 0.5, xMax: 6.0,
    yMin: -3.0, yMax: 3.0,
    zMin: -2, zMax: 1
};

/* ═══════════════════════════════════════════
   BACKGROUND GLOW — Soft radial gradient
   behind the mesh to give it depth
   ═══════════════════════════════════════════ */
function BackgroundGlow() {
    return (
        <Billboard position={[4, 0, -5]} scale={[25, 25, 1]}>
            <meshBasicMaterial transparent opacity={0.6} depthWrite={false} toneMapped={false}>
                <canvasTexture
                    attach="map"
                    image={createRadialGradientCanvas()}
                    needsUpdate={true} // only needs one update really
                />
            </meshBasicMaterial>
        </Billboard>
    );
}

// Helper to create the gradient texture
function createRadialGradientCanvas() {
    const canvas = document.createElement("canvas");
    canvas.width = 128;
    canvas.height = 128;
    const ctx = canvas.getContext("2d");
    if (ctx) {
        const grad = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
        grad.addColorStop(0, "rgba(14, 165, 233, 0.3)"); // center glow (blue)
        grad.addColorStop(0.4, "rgba(5, 5, 20, 0.1)");
        grad.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, 128, 128);
    }
    return canvas;
}

/* ═══════════════════════════════════════════
   ARCHITECTURAL MESH — Nodes + Lines
   ═══════════════════════════════════════════ */
function ArchitecturalMesh() {
    const linesRef = useRef<THREE.LineSegments>(null);

    // 1. Generate Static Nodes (InstancedMesh)
    const { positions, velocities } = useMemo(() => {
        const pos = new Float32Array(NODE_COUNT * 3);
        const vel = new Float32Array(NODE_COUNT * 3);

        for (let i = 0; i < NODE_COUNT; i++) {
            // Constrained to right side
            pos[i * 3] = BOUNDS.xMin + Math.random() * (BOUNDS.xMax - BOUNDS.xMin);
            pos[i * 3 + 1] = BOUNDS.yMin + Math.random() * (BOUNDS.yMax - BOUNDS.yMin);
            pos[i * 3 + 2] = BOUNDS.zMin + Math.random() * (BOUNDS.zMax - BOUNDS.zMin);

            // Ultra slow drift
            vel[i * 3] = (Math.random() - 0.5) * 0.002;
            vel[i * 3 + 1] = (Math.random() - 0.5) * 0.0015;
            vel[i * 3 + 2] = (Math.random() - 0.5) * 0.001;
        }
        return { positions: pos, velocities: vel };
    }, []);

    // 2. Line Geometry State
    const maxLines = NODE_COUNT * (NODE_COUNT - 1) / 2;
    const linePositions = useMemo(() => new Float32Array(maxLines * 6), [maxLines]);
    const lineColors = useMemo(() => new Float32Array(maxLines * 6), [maxLines]);

    // Pulse State
    const pulseState = useRef({
        activeIdx: -1,
        progress: 0,
        nextPulse: 2,
    });

    // Animation Loop
    useFrame((state) => {
        const t = state.clock.elapsedTime;

        // Update Node Positions
        for (let i = 0; i < NODE_COUNT; i++) {
            const ix = i * 3;
            positions[ix] += velocities[ix];
            positions[ix + 1] += velocities[ix + 1];
            positions[ix + 2] += velocities[ix + 2];

            // Soft boundary check (bounce)
            if (positions[ix] < BOUNDS.xMin || positions[ix] > BOUNDS.xMax) velocities[ix] *= -1;
            if (positions[ix + 1] < BOUNDS.yMin || positions[ix + 1] > BOUNDS.yMax) velocities[ix + 1] *= -1;
            if (positions[ix + 2] < BOUNDS.zMin || positions[ix + 2] > BOUNDS.zMax) velocities[ix + 2] *= -1;
        }

        // Rebuild Lines
        if (linesRef.current) {
            const geom = linesRef.current.geometry;
            const posAttr = geom.attributes.position as THREE.BufferAttribute;
            const colAttr = geom.attributes.color as THREE.BufferAttribute;
            let lineIdx = 0;
            let connectionIdx = 0;

            // Pulse Logic
            const ps = pulseState.current;
            if (ps.nextPulse > 0) ps.nextPulse -= state.clock.getDelta();
            else {
                ps.activeIdx = Math.floor(Math.random() * maxLines); // roughly targets a connection
                ps.progress = 0;
                ps.nextPulse = 4 + Math.random() * 3;
            }
            if (ps.progress < 1) ps.progress += 0.01;

            for (let i = 0; i < NODE_COUNT; i++) {
                for (let j = i + 1; j < NODE_COUNT; j++) {
                    const x1 = positions[i * 3], y1 = positions[i * 3 + 1], z1 = positions[i * 3 + 2];
                    const x2 = positions[j * 3], y2 = positions[j * 3 + 1], z2 = positions[j * 3 + 2];
                    const dist = Math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2 + (z1 - z2) ** 2);

                    if (dist < CONNECTION_DIST) {
                        const base = lineIdx * 6;

                        // Set coords
                        linePositions[base] = x1; linePositions[base + 1] = y1; linePositions[base + 2] = z1;
                        linePositions[base + 3] = x2; linePositions[base + 4] = y2; linePositions[base + 5] = z2;

                        // Colors
                        // Base visibility higher (0.3 - 0.5 depending on dist)
                        const fade = Math.pow(1 - dist / CONNECTION_DIST, 1.5); // non-linear fade

                        let r = GRID_COLOR.r, g = GRID_COLOR.g, b = GRID_COLOR.b;

                        // Pulse logic
                        // If this connection index matches active pulse (approx)
                        // Ideally we'd map connectionIdx exactly.
                        if (connectionIdx === ps.activeIdx && ps.progress < 1) {
                            const pulseIntensity = Math.sin(ps.progress * Math.PI); // 0 -> 1 -> 0
                            r = THREE.MathUtils.lerp(r, PULSE_COLOR.r, pulseIntensity);
                            g = THREE.MathUtils.lerp(g, PULSE_COLOR.g, pulseIntensity);
                            b = THREE.MathUtils.lerp(b, PULSE_COLOR.b, pulseIntensity);
                        }

                        // Assign colors
                        lineColors[base] = r * fade;
                        lineColors[base + 1] = g * fade;
                        lineColors[base + 2] = b * fade;
                        lineColors[base + 3] = r * fade;
                        lineColors[base + 4] = g * fade;
                        lineColors[base + 5] = b * fade;

                        lineIdx++;
                    }
                    connectionIdx++;
                }
            }

            geom.setDrawRange(0, lineIdx * 2);
            posAttr.needsUpdate = true;
            colAttr.needsUpdate = true;
        }
    });

    return (
        <group>
            {/* 2. Structured Nodes (Instances) */}
            <Instances range={NODE_COUNT}>
                <sphereGeometry args={[0.055, 16, 16]} />
                <meshBasicMaterial color="#0ea5e9" toneMapped={false} />
                {Array.from({ length: NODE_COUNT }).map((_, i) => (
                    <NodeInstance key={i} index={i} positions={positions} />
                ))}
            </Instances>

            {/* 3. Connecting Lines */}
            <lineSegments ref={linesRef}>
                <bufferGeometry>
                    <bufferAttribute attach="attributes-position" args={[linePositions, 3]} />
                    <bufferAttribute attach="attributes-color" args={[lineColors, 3]} />
                </bufferGeometry>
                <lineBasicMaterial
                    vertexColors
                    transparent
                    opacity={0.3} // Targeted visibility
                    blending={THREE.AdditiveBlending}
                    depthWrite={false}
                />
            </lineSegments>
        </group>
    );
}

// Helper to update instance position every frame
function NodeInstance({ index, positions }: { index: number; positions: Float32Array }) {
    const ref = useRef<THREE.Group>(null); // Instance is a pseudo-object
    useFrame(() => {
        if (!ref.current) return;
        ref.current.position.set(
            positions[index * 3],
            positions[index * 3 + 1],
            positions[index * 3 + 2]
        );
    });
    return <Instance ref={ref as any} />;
}

/* ═══════════════════════════════════════════
   PARALLAX CONTAINER
   ═══════════════════════════════════════════ */
function ParallaxContainer({ children }: { children: React.ReactNode }) {
    const group = useRef<THREE.Group>(null);
    useFrame(() => {
        if (!group.current) return;
        const scrollY = window.scrollY;
        group.current.rotation.y = scrollY * 0.0002;
        group.current.position.y = -scrollY * 0.001;
    });
    return <group ref={group}>{children}</group>;
}

/* ═══════════════════════════════════════════
   MAIN COMPONENT
   ═══════════════════════════════════════════ */
export default function CloudWorld() {
    return (
        <ParallaxContainer>
            <BackgroundGlow />
            <ArchitecturalMesh />
        </ParallaxContainer>
    );
}
