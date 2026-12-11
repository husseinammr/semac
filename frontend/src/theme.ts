export function applyTheme(t: string) {
  document.documentElement.classList.toggle("dark", t === "dark");
  localStorage.setItem("semac_theme", t);
}
export const currentTheme = () => (localStorage.getItem("semac_theme") === "dark" ? "dark" : "light");
applyTheme(currentTheme());
