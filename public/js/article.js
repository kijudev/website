const article = document.querySelector(".article");
const button = article.querySelector("button");

button.addEventListener("click", () => {
  button.textContent = article.lang === "en" ? "English" : "Polski";
  article.lang = article.lang === "en" ? "pl" : "en";
});
