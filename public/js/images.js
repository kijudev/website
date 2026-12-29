const reveal = (img) => img.closest(".lazy-image")?.classList.add("is-loaded");

const watch = (img) => {
  if (img.complete && img.naturalWidth) {
    reveal(img);
  } else {
    img.addEventListener("load", () => reveal(img), { once: true });
  }
};

document.querySelectorAll(".lazy-image img").forEach(watch);

new MutationObserver((mutations) => {
  for (const { addedNodes } of mutations) {
    for (const node of addedNodes) {
      if (node.nodeType !== Node.ELEMENT_NODE) continue;
      if (node.matches(".lazy-image img")) watch(node);

      node.querySelectorAll(".lazy-image img").forEach(watch);
    }
  }
}).observe(document.documentElement, { childList: true, subtree: true });
