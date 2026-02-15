import { Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import CloudWorld from "./CloudWorld";

function Loader() {
    return null;
}

export default function SceneCanvas() {
    return (
        <Canvas
            camera={{ position: [0, 0, 8], fov: 45, near: 0.1, far: 50 }}
            dpr={[1, 1.5]}
            gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
            style={{ background: "transparent" }}
        >
            <Suspense fallback={<Loader />}>
                {/* Very subtle ambient fill */}
                <ambientLight intensity={0.03} />

                {/* Scene */}
                <CloudWorld />
            </Suspense>
        </Canvas>
    );
}
