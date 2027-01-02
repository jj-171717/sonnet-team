// Pass this function to page.evaluate during active play, with a visible tab.
({device, action}) => new Promise((resolve, reject) => {
  const viewport = [innerWidth, innerHeight];
  const frame_ms = [];
  let previous, start, request;
  const timer = setTimeout(() => finish("No stable frame sample"), 15000);
  const hidden = () => finish("Visibility changed");
  const resized = () => finish("Viewport changed");

  function finish(error) {
    clearTimeout(timer);
    cancelAnimationFrame(request);
    document.removeEventListener("visibilitychange", hidden);
    removeEventListener("resize", resized);
    if (error) reject(new Error(error));
    else resolve({device, action, viewport, frame_ms});
  }

  function tick(now) {
    if (document.hidden) return hidden();
    if (previous !== undefined) frame_ms.push(now - previous);
    previous = now;
    start ??= now;
    if (now - start >= 2500 && frame_ms.length >= 20) return finish();
    request = requestAnimationFrame(tick);
  }

  document.addEventListener("visibilitychange", hidden);
  addEventListener("resize", resized);
  request = requestAnimationFrame(tick);
})
