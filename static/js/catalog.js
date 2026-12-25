document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    );

    const forms = document.querySelectorAll(
        ".product-form"
    );

    function animate(element, keyframes, options) {

        if (
            !element ||
            reducedMotion.matches ||
            typeof element.animate !== "function"
        ) {
            return;
        }

        return element.animate(
            keyframes,
            options
        );
    }

    // ENTRADA DO CABECALHO

    const heading = document.querySelector(
        ".page-heading"
    );

    animate(
        heading,
        [
            {
                opacity: 0.5,
                transform: "translateY(8px)"
            },
            {
                opacity: 1,
                transform: "translateY(0)"
            }
        ],
        {
            duration: 280,
            easing: "ease-out"
        }
    );

    // ENTRADA PROGRESSIVA DOS CAMPOS

    forms.forEach((form) => {

        const fields = form.querySelectorAll(
            ".form-group"
        );

        fields.forEach((field, index) => {

            animate(
                field,
                [
                    {
                        opacity: 0.6,
                        transform: "translateY(7px)"
                    },
                    {
                        opacity: 1,
                        transform: "translateY(0)"
                    }
                ],
                {
                    duration: 300,
                    delay: Math.min(index * 25, 200),
                    easing: "cubic-bezier(0.22, 1, 0.36, 1)",
                    fill: "backwards"
                }
            );

        });

    });

    // ANIMACAO DOS PRODUTOS

    const cards = document.querySelectorAll(
        ".product-card"
    );

    cards.forEach((card, index) => {

        animate(
            card,
            [
                {
                    opacity: 0.5,
                    transform: "translateY(10px)"
                },
                {
                    opacity: 1,
                    transform: "translateY(0)"
                }
            ],
            {
                duration: 320,
                delay: Math.min(index * 40, 240),
                easing: "ease-out",
                fill: "backwards"
            }
        );

    });

    // FEEDBACK DOS BOTOES

    const buttons = document.querySelectorAll(
        ".product-form .btn, " +
        ".catalog-inline-create, " +
        ".product-actions .btn"
    );

    buttons.forEach((button) => {

        button.addEventListener("pointerdown", () => {

            animate(
                button,
                [
                    { transform: "scale(1)" },
                    { transform: "scale(0.97)" },
                    { transform: "scale(1)" }
                ],
                {
                    duration: 180,
                    easing: "ease-out"
                }
            );

        });

    });

    // FEEDBACK NA SELECAO DE OPCOES

    document.querySelectorAll(
        ".product-form select"
    ).forEach((select) => {

        select.addEventListener("change", () => {

            animate(
                select,
                [
                    {
                        boxShadow:
                            "0 0 0 5px rgba(146,84,184,0.18)"
                    },
                    {
                        boxShadow:
                            "0 0 0 0 rgba(146,84,184,0)"
                    }
                ],
                {
                    duration: 350,
                    easing: "ease-out"
                }
            );

        });

    });

    // FEEDBACK DE VALIDACAO

    forms.forEach((form) => {

        form.addEventListener("invalid", (event) => {

            animate(
                event.target,
                [
                    { transform: "translateX(0)" },
                    { transform: "translateX(-3px)" },
                    { transform: "translateX(3px)" },
                    { transform: "translateX(0)" }
                ],
                {
                    duration: 220,
                    easing: "ease-in-out"
                }
            );

        }, true);

    });

    console.info("Asas Catalog inicializado.");

});