const styles = getComputedStyle(document.documentElement);

for (const element of document.querySelectorAll("[data-token]")) {
  const name = element.dataset.token;
  const value = styles.getPropertyValue(name).trim();
  const inText = element.classList.contains("note");

  element.textContent = inText ? value : `${name}: ${value}`;
}
