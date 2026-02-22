// Kořen dokumentu + tlačítko pro přepnutí tématu.
const root = document.documentElement;
const toggle = document.getElementById("theme-toggle");

// Obnovení posledního zvoleného režimu.
const savedTheme = localStorage.getItem("notes-theme");
if (savedTheme === "dark" || savedTheme === "light") {
    root.setAttribute("data-theme", savedTheme);
}

if (toggle) {
    toggle.addEventListener("click", () => {
        // Přepnutí light <-> dark a uložení preference.
        const current = root.getAttribute("data-theme") || "light";
        const next = current === "light" ? "dark" : "light";
        root.setAttribute("data-theme", next);
        localStorage.setItem("notes-theme", next);
    });
}
