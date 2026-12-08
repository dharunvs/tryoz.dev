import React, { useEffect, useRef } from "react";

// You can pass the exact tryoz logo image to 'src'.
// If you're importing this in Layout.jsx, update the call to:
// <ParticleLogo src="/images/your-tryoz-wordmark.png" />
export function ParticleLogo({
  src = "/images/hiringbae-wordmark.png", // Copied the exact image from poc-10
  className = "site-footer-particle-mark",
  radius = 130,
  compactHorizontalGap = false,
  sampleStep = 3.2,
  particleSize = 2,
  alphaThreshold = 58,
  minParticleGap = 1.8,
  sampleRadiusRatio = 0.32
}) {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    if (!context) return;

    let mouse = { x: -9999, y: -9999 };
    const dots = [];
    let width = 0;
    let height = 0;
    let pixelRatio = 1;
    let step = sampleStep;
    let animationFrame = 0;
    let visibleBounds = null;
    const image = new window.Image();

    const getVisibleBounds = () => {
      if (visibleBounds) return visibleBounds;

      const mask = document.createElement("canvas");
      mask.width = image.naturalWidth;
      mask.height = image.naturalHeight;
      const maskContext = mask.getContext("2d", { willReadFrequently: true });
      if (!maskContext) return null;

      maskContext.drawImage(image, 0, 0);
      const pixels = maskContext.getImageData(0, 0, mask.width, mask.height).data;
      let left = mask.width;
      let top = mask.height;
      let right = 0;
      let bottom = 0;

      for (let y = 0; y < mask.height; y += 1) {
        for (let x = 0; x < mask.width; x += 1) {
          const alpha = pixels[(y * mask.width + x) * 4 + 3];
          if (alpha > 16) {
            left = Math.min(left, x);
            top = Math.min(top, y);
            right = Math.max(right, x);
            bottom = Math.max(bottom, y);
          }
        }
      }

      if (right <= left || bottom <= top) return null;
      visibleBounds = {
        left,
        top,
        width: right - left + 1,
        height: bottom - top + 1
      };
      return visibleBounds;
    };

    const buildDots = () => {
      if (!image.complete || image.naturalWidth <= 0 || image.naturalHeight <= 0) return;
      const bounds = getVisibleBounds();
      if (!bounds) return;

      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      pixelRatio = ratio;
      const parent = canvas.parentElement;
      width = Math.max(1, Math.floor((canvas.offsetWidth || parent?.clientWidth || 800) * ratio));
      height = Math.max(1, Math.floor((canvas.offsetHeight || parent?.clientHeight || 200) * ratio));
      step = Math.max(3, Math.floor(sampleStep * ratio));
      canvas.width = width;
      canvas.height = height;
      dots.length = 0;

      const temp = document.createElement("canvas");
      temp.width = width;
      temp.height = height;
      const tempContext = temp.getContext("2d", { willReadFrequently: true });
      if (!tempContext) return;

      tempContext.clearRect(0, 0, width, height);
      const splitGap = (() => {
        if (!compactHorizontalGap) return null;

        const mask = document.createElement("canvas");
        mask.width = image.naturalWidth;
        mask.height = image.naturalHeight;
        const maskContext = mask.getContext("2d", { willReadFrequently: true });
        if (!maskContext) return null;

        maskContext.drawImage(image, 0, 0);
        const maskPixels = maskContext.getImageData(0, 0, mask.width, mask.height).data;
        const columns = [];

        for (let x = bounds.left; x < bounds.left + bounds.width; x += 1) {
          let hasInk = false;
          for (let y = bounds.top; y < bounds.top + bounds.height; y += 1) {
            if (maskPixels[(y * mask.width + x) * 4 + 3] > 16) {
              hasInk = true;
              break;
            }
          }
          columns.push(hasInk);
        }

        let bestStart = 0;
        let bestLength = 0;
        let currentStart = 0;
        let currentLength = 0;
        const edgeGuard = Math.floor(bounds.width * 0.04);

        columns.forEach((hasInk, index) => {
          if (!hasInk) {
            if (currentLength === 0) currentStart = index;
            currentLength += 1;
            return;
          }

          if (currentLength > bestLength && currentStart > edgeGuard && currentStart + currentLength < columns.length - edgeGuard) {
            bestStart = currentStart;
            bestLength = currentLength;
          }
          currentLength = 0;
        });

        if (currentLength > bestLength && currentStart > edgeGuard && currentStart + currentLength < columns.length - edgeGuard) {
          bestStart = currentStart;
          bestLength = currentLength;
        }

        if (bestLength < bounds.width * 0.018) return null;
        return {
          start: bounds.left + bestStart,
          end: bounds.left + bestStart + bestLength - 1,
          width: bestLength
        };
      })();

      if (splitGap) {
        const leftWidth = splitGap.start - bounds.left;
        const rightLeft = splitGap.end + 1;
        const rightWidth = bounds.left + bounds.width - rightLeft;
        const compactGapWidth = Math.max(1, splitGap.width * 0.58);
        const sourceWidth = leftWidth + compactGapWidth + rightWidth;
        const scale = Math.min((width * 0.98) / sourceWidth, (height * 0.98) / bounds.height);
        const imageHeight = bounds.height * scale;
        const drawLeft = (width - sourceWidth * scale) / 2;
        const drawTop = (height - imageHeight) / 2;

        tempContext.drawImage(
          image,
          bounds.left,
          bounds.top,
          leftWidth,
          bounds.height,
          drawLeft,
          drawTop,
          leftWidth * scale,
          imageHeight
        );
        tempContext.drawImage(
          image,
          rightLeft,
          bounds.top,
          rightWidth,
          bounds.height,
          drawLeft + (leftWidth + compactGapWidth) * scale,
          drawTop,
          rightWidth * scale,
          imageHeight
        );
      } else {
        const scale = Math.min((width * 0.98) / bounds.width, (height * 0.98) / bounds.height);
        const imageWidth = bounds.width * scale;
        const imageHeight = bounds.height * scale;
        tempContext.drawImage(
          image,
          bounds.left,
          bounds.top,
          bounds.width,
          bounds.height,
          (width - imageWidth) / 2,
          (height - imageHeight) / 2,
          imageWidth,
          imageHeight
        );
      }

      const pixels = tempContext.getImageData(0, 0, width, height).data;
      const sampleRadius = Math.max(1, Math.floor(step * sampleRadiusRatio));
      const hasInk = (centerX, centerY) => {
        let bestAlpha = alphaThreshold;
        const minX = Math.max(0, centerX - sampleRadius);
        const maxX = Math.min(width - 1, centerX + sampleRadius);
        const minY = Math.max(0, centerY - sampleRadius);
        const maxY = Math.min(height - 1, centerY + sampleRadius);

        for (let sampleY = minY; sampleY <= maxY; sampleY += 1) {
          for (let sampleX = minX; sampleX <= maxX; sampleX += 1) {
            const alpha = pixels[(sampleY * width + sampleX) * 4 + 3];
            if (alpha > bestAlpha) {
              bestAlpha = alpha;
            }
          }
        }

        return bestAlpha > alphaThreshold;
      };

      const start = Math.floor(step / 2);
      for (let y = start; y < height; y += step) {
        for (let x = start; x < width; x += step) {
          if (hasInk(x, y)) {
            dots.push({ x, y, ox: x, oy: y });
          }
        }
      }
    };

    const onMove = (event) => {
      const rect = canvas.getBoundingClientRect();
      const ratio = width / Math.max(1, rect.width);
      mouse = { x: (event.clientX - rect.left) * ratio, y: (event.clientY - rect.top) * ratio };
    };

    const onLeave = () => {
      mouse = { x: -9999, y: -9999 };
    };

    const draw = () => {
      const particleColor = window.getComputedStyle(canvas).getPropertyValue("--footer-particle-color").trim() || "rgba(255, 255, 255, 0.6)";
      context.clearRect(0, 0, width, height);
      context.globalAlpha = 1;
      context.imageSmoothingEnabled = false;
      context.fillStyle = particleColor;
      const gapSize = Math.max(1, Math.round(minParticleGap * pixelRatio));
      const maxDotSize = Math.max(1, step - gapSize);
      const dotSize = Math.max(1, Math.min(Math.round(particleSize), maxDotSize));

      context.beginPath();
      for (let i = 0; i < dots.length; i++) {
        const dot = dots[i];
        const dx = dot.x - mouse.x;
        const dy = dot.y - mouse.y;
        const distance = Math.sqrt(dx * dx + dy * dy);
        
        if (distance > 0 && distance < radius) {
          const force = (radius - distance) / radius;
          dot.x += (dx / distance) * force * 3.4;
          dot.y += (dy / distance) * force * 3.4;
        } else {
          dot.x += (dot.ox - dot.x) * 0.15; // Faster spring back for snappier feel
          dot.y += (dot.oy - dot.y) * 0.15;
        }
        
        // Use rect instead of fillRect for massive batch rendering performance
        context.rect(dot.x, dot.y, dotSize, dotSize);
      }
      context.fill(); // Single draw call
      
      animationFrame = requestAnimationFrame(draw);
    };

    let resizeTimeout;
    const debouncedBuildDots = () => {
      clearTimeout(resizeTimeout);
      resizeTimeout = setTimeout(buildDots, 150);
    };

    const resizeObserver = new ResizeObserver(debouncedBuildDots);
    resizeObserver.observe(canvas);
    canvas.addEventListener("mousemove", onMove);
    canvas.addEventListener("mouseleave", onLeave);

    image.onload = buildDots;
    image.src = src;
    if (image.complete) buildDots();
    draw();

    return () => {
      cancelAnimationFrame(animationFrame);
      resizeObserver.disconnect();
      clearTimeout(resizeTimeout);
      canvas.removeEventListener("mousemove", onMove);
      canvas.removeEventListener("mouseleave", onLeave);
    };
  }, [alphaThreshold, compactHorizontalGap, minParticleGap, particleSize, radius, sampleRadiusRatio, sampleStep, src]);

  return (
    <div style={{ width: '100%', height: '300px', position: 'relative' }}>
      <canvas className={className} ref={ref} style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', display: 'block' }} />
    </div>
  );
}
