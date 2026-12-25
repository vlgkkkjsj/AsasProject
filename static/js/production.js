document.addEventListener("DOMContentLoaded", () => {
    const addButton = document.getElementById("add-material");
    const container = document.getElementById("material-formset");
    const template = document.getElementById("empty-material-form");
    const totalForms = document.getElementById("id_items-TOTAL_FORMS");
    const maxForms = document.getElementById("id_items-MAX_NUM_FORMS");

    if (addButton && container && template && totalForms) {
        const maximum = Number(maxForms?.value || 100);

        addButton.addEventListener("click", () => {
            const index = Number(totalForms.value);

            if (index >= maximum) {
                alert("Limite de materiais atingido.");
                return;
            }

            const fragment = template.content.cloneNode(true);

            fragment.querySelectorAll("*").forEach(element => {
                Array.from(element.attributes).forEach(attribute => {
                    if (attribute.value.includes("__prefix__")) {
                        element.setAttribute(
                            attribute.name,
                            attribute.value.replace(/__prefix__/g, index)
                        );
                    }
                });
            });

            container.appendChild(fragment);
            totalForms.value = index + 1;

            if (window.lucide) {
                window.lucide.createIcons();
            }
        });
    }

    document.querySelectorAll("[data-confirm]").forEach(element => {
        element.addEventListener("click", event => {
            if (!window.confirm(element.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });
});