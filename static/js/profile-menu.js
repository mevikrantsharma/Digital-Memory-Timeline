document.addEventListener("DOMContentLoaded", () => {
    const menus = document.querySelectorAll("[data-profile-menu]");

    menus.forEach((menu) => {
        const trigger = menu.querySelector(".profile-trigger");
        const panel = menu.querySelector(".profile-dropdown");

        if (!trigger || !panel) {
            return;
        }

        const closeMenu = () => {
            trigger.setAttribute("aria-expanded", "false");
            panel.hidden = true;
        };

        const openMenu = () => {
            trigger.setAttribute("aria-expanded", "true");
            panel.hidden = false;
        };

        trigger.addEventListener("click", () => {
            const isOpen = trigger.getAttribute("aria-expanded") === "true";
            if (isOpen) {
                closeMenu();
                return;
            }
            openMenu();
        });

        document.addEventListener("click", (event) => {
            if (!menu.contains(event.target)) {
                closeMenu();
            }
        });

        menu.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                closeMenu();
                trigger.focus();
            }
        });
    });
});
