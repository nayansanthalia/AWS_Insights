import { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

export default function CameraController() {
    const targetPos = useRef(new THREE.Vector3());

    useFrame((state) => {
        const t = state.clock.elapsedTime;
        const cam = state.camera;

        // Slow cinematic orbit — higher and further back for full scene visibility
        const orbitSpeed = 0.05;
        const orbitRadius = 8;
        const tx = Math.sin(t * orbitSpeed) * orbitRadius;
        const tz = Math.cos(t * orbitSpeed) * orbitRadius;
        const ty = 2.5 + Math.sin(t * 0.035) * 0.8;

        targetPos.current.set(tx, ty, tz);
        cam.position.lerp(targetPos.current, 0.012);
        cam.lookAt(0, 0, 0);
    });

    return null;
}
