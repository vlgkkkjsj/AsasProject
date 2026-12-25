document.addEventListener("DOMContentLoaded", () => {

    // Inicialização dos ícones Lucide.

    if (window.lucide) {
        window.lucide.createIcons();
    }

    // Elementos da navegação mobile.

    const sidebar = document.getElementById("sidebar");

    const menuToggle = document.getElementById(
        "menuToggle"
    );

    const overlay = document.getElementById(
        "sidebarOverlay"
    );

    if (!sidebar || !menuToggle || !overlay) {
        return;
    }

    function openSidebar() {

        sidebar.classList.add("open");
        overlay.classList.add("active");

        document.body.classList.add("menu-open");

        menuToggle.setAttribute(
            "aria-expanded",
            "true"
        );
    }

    function closeSidebar() {

        sidebar.classList.remove("open");
        overlay.classList.remove("active");

        document.body.classList.remove("menu-open");

        menuToggle.setAttribute(
            "aria-expanded",
            "false"
        );
    }

    menuToggle.addEventListener("click", () => {

        if (sidebar.classList.contains("open")) {
            closeSidebar();
        } else {
            openSidebar();
        }

    });

    overlay.addEventListener("click", closeSidebar);

    document.addEventListener("keydown", (event) => {

        if (event.key === "Escape") {
            closeSidebar();
        }

    });

    window.addEventListener("resize", () => {

        if (window.innerWidth > 900) {
            closeSidebar();
        }

    });

});