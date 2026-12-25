(() => {

    function start() {

        const doc = document;
        const body = doc.body;

        const dock = doc.getElementById("asas-dock");
        const menu = doc.getElementById("asas-menu");

        const root =
            doc.querySelector("[data-asas-main]")
            || doc.querySelector("main");

        if (!root) {
            return;
        }

        const mobile = matchMedia(
            "(max-width: 820px)"
        );

        const sidebar =
            doc.querySelector("[data-asas-menu]")
            || doc.querySelector(".sidebar");

        const canMove = Boolean(
            dock
            && menu
            && sidebar
            && !sidebar.contains(root)
            && !sidebar.contains(dock)
            && menu.showModal
        );

        const marker = doc.createComment(
            "Posição original da sidebar"
        );

        const links = menu?.querySelector(".asas-links");

        const more = dock?.querySelector("button");

        const current = location.pathname;

        const attrs = new Map();

        const wrappers = [];

        const controls = [];


        function remember(element, name, value) {

            if (!attrs.has(element)) {
                attrs.set(element, new Map());
            }

            const old = attrs.get(element);

            if (!old.has(name)) {

                old.set(
                    name,
                    element.getAttribute(name)
                );

            }

            element.setAttribute(name, value);

        }


        function enableMenu() {

            if (!dock || !menu) {
                return;
            }

            if (canMove && !marker.isConnected) {

                sidebar.before(marker);

                menu.append(sidebar);

                sidebar.classList.add("asas-sidebar");

                links.hidden = true;

            }

            more.hidden = !menu.showModal;

            root.querySelectorAll(
                ".commercial-nav a, " +
                ".production-nav a, " +
                ".inventory-nav a, " +
                ".finance-nav a"
            ).forEach(link => {

                if (link.pathname === current) {

                    remember(
                        link,
                        "aria-current",
                        "page"
                    );

                }

            });

            const active = [...dock.querySelectorAll("a")]

                .filter(link =>
                    link.pathname === current
                    || (
                        link.pathname !== "/"
                        && current.startsWith(
                            link.pathname
                        )
                    )
                )

                .sort(
                    (a, b) =>
                        b.pathname.length
                        - a.pathname.length
                )[0];

            if (active) {

                remember(
                    active,
                    "aria-current",
                    "page"
                );

            }

        }


        function prepareTable(table) {

            if (table.dataset.asasReady) {
                return;
            }

            remember(
                table,
                "data-asas-ready",
                "1"
            );

            const head = table.tHead;

            const labels =
                head && head.rows.length === 1

                    ? Array.from(
                        head.rows[0].cells,
                        th => th.textContent.trim()
                    )

                    : [];

            const rows = Array.from(
                table.tBodies
            ).flatMap(
                group => Array.from(group.rows)
            );

            const empty = row =>
                row.cells.length === 1
                && row.cells[0].colSpan === labels.length;

            const simple =
                labels.length >= 2

                && !table.tFoot

                && !table.hasAttribute("data-asas-grid")

                && !table.querySelector(
                    "thead [colspan], " +
                    "thead [rowspan], " +
                    "table, " +
                    "thead input, " +
                    "thead button, " +
                    "thead a"
                )

                && rows.every(row =>

                    empty(row)

                    || (

                        row.cells.length === labels.length

                        && [...row.cells].every(cell =>
                            cell.tagName === "TD"
                            && cell.rowSpan === 1
                            && cell.colSpan === 1
                        )

                    )

                );


            if (!simple) {

                const wrap = doc.createElement("div");

                wrap.className = "asas-scroll";

                table.before(wrap);

                wrap.append(table);

                wrappers.push(wrap);

                return;

            }


            if (labels.length === 2) {

                table.classList.add("asas-pair");

                return;

            }


            table.classList.add("asas-cards");


            rows.forEach(row => {

                if (empty(row)) {

                    row.classList.add("asas-empty");

                    return;

                }

                Array.from(row.cells).forEach(
                    (cell, index) => {

                        const label = labels[index];

                        const actions =
                            /^aç(ões|ão)$/i.test(label)

                            || (
                                !label
                                && cell.querySelector(
                                    "button,a,form"
                                )
                            );

                        if (actions) {

                            cell.classList.add(
                                "asas-actions"
                            );

                            cell.querySelectorAll(
                                "a[title],button[title]"
                            ).forEach(element => {

                                if (
                                    !element.textContent.trim()
                                    && !element.hasAttribute(
                                        "aria-label"
                                    )
                                ) {

                                    remember(
                                        element,
                                        "aria-label",
                                        element.title
                                    );

                                }

                            });

                        } else if (label) {

                            remember(
                                cell,
                                "data-asas-label",
                                label
                            );

                            if (
                                /^(disponível|saldo disponível|total|valor)$/i
                                    .test(label)
                            ) {

                                cell.classList.add(
                                    "asas-highlight"
                                );

                            }

                        }

                    }

                );

            });

        }


        function prepareField(input) {

            if (
                input.disabled
                || input.readOnly
                || input.type === "hidden"
            ) {
                return;
            }

            const name = input.name.split("-").pop();

            const quantity =
                name === "quantity"
                && input.type === "number"
                && (!input.step || input.step === "1");

            if (!input.hasAttribute("inputmode")) {

                if (input.type === "number") {

                    remember(
                        input,
                        "inputmode",
                        quantity
                        || input.step === "1"
                        || name === "installments"

                            ? "numeric"

                            : "decimal"
                    );

                } else if (
                    ["phone", "telefone", "customer_phone"]
                        .includes(name)
                ) {

                    remember(
                        input,
                        "inputmode",
                        "tel"
                    );

                }

            }

            if (
                !quantity

                || input.closest("label")

                || !input.closest(
                    ".commercial-container," +
                    ".commercial-form," +
                    "[data-asas-sale]"
                )

                || input.closest(".asas-qty")

                || input.name.includes("__prefix__")
            ) {
                return;
            }

            const box = doc.createElement("span");

            box.className = "asas-qty";

            input.before(box);

            box.append(input);

            controls.push([box, input]);


            [-1, 1].forEach(direction => {

                const button =
                    doc.createElement("button");

                button.className = "asas-step";

                button.type = "button";

                button.textContent =
                    direction === 1 ? "+" : "−";

                button.setAttribute(
                    "aria-label",
                    direction === 1

                        ? "Aumentar quantidade"

                        : "Diminuir quantidade"
                );

                button.addEventListener("click", () => {

                    if (
                        input.disabled
                        || input.readOnly
                    ) {
                        return;
                    }

                    const min =
                        input.min === ""

                            ? 1

                            : Number(input.min);

                    const max =
                        input.max === ""

                            ? Infinity

                            : Number(input.max);

                    const value = input.valueAsNumber;

                    const next =
                        Number.isFinite(value)

                            ? value + direction

                            : min;

                    if (
                        !Number.isSafeInteger(next)
                        || next < min
                        || next > max
                    ) {
                        return;
                    }

                    input.value = String(next);

                    input.dispatchEvent(
                        new Event(
                            "input",
                            { bubbles: true }
                        )
                    );

                    input.dispatchEvent(
                        new Event(
                            "change",
                            { bubbles: true }
                        )
                    );

                });

                if (direction === 1) {

                    box.append(button);

                } else {

                    box.prepend(button);

                }

            });

        }


        function focusChanged() {

            const typing = doc.activeElement?.matches(

                "textarea," +

                "input:not(" +
                    "[type=button]," +
                    "[type=submit]," +
                    "[type=checkbox]," +
                    "[type=radio]," +
                    "[type=file]" +
                ")," +

                "[contenteditable=true]"

            );

            body.classList.toggle(
                "asas-typing",
                mobile.matches && Boolean(typing)
            );

        }


        function adapt() {

            if (mobile.matches) {

                body.classList.add("asas-enabled");

                body.classList.toggle(
                    "asas-guest",
                    !dock
                );

                root.classList.add("asas-root");

                enableMenu();

                root.querySelectorAll(
                    "table:not(table table)"
                ).forEach(prepareTable);

                root.querySelectorAll(
                    "input[name]"
                ).forEach(prepareField);

                focusChanged();

            } else if (
                body.classList.contains("asas-enabled")
            ) {

                if (menu?.open) {
                    menu.close();
                }

                if (marker.isConnected) {

                    marker.replaceWith(sidebar);

                    sidebar.classList.remove(
                        "asas-sidebar"
                    );

                    links.hidden = false;

                }

                controls.splice(0).forEach(
                    ([box, input]) =>
                        box.replaceWith(input)
                );

                wrappers.splice(0).forEach(
                    wrap =>
                        wrap.replaceWith(
                            ...wrap.childNodes
                        )
                );

                const classes = [

                    "asas-cards",
                    "asas-actions",
                    "asas-highlight",
                    "asas-pair",
                    "asas-empty"

                ];

                root.querySelectorAll(

                    classes.map(
                        name => "." + name
                    ).join(",")

                ).forEach(
                    element =>
                        element.classList.remove(
                            ...classes
                        )
                );

                attrs.forEach((previous, element) => {

                    previous.forEach((value, name) => {

                        if (value === null) {

                            element.removeAttribute(name);

                        } else {

                            element.setAttribute(
                                name,
                                value
                            );

                        }

                    });

                });

                attrs.clear();

                root.classList.remove("asas-root");

                body.classList.remove(
                    "asas-enabled",
                    "asas-typing",
                    "asas-guest"
                );

            }

        }


        if (menu && more) {

            more.addEventListener(
                "click",
                () => menu.showModal()
            );

            menu.querySelector(".asas-cap button")

                .addEventListener(
                    "click",
                    () => menu.close()
                );

            window.addEventListener(
                "pagehide",
                () => {

                    if (menu.open) {
                        menu.close();
                    }

                }
            );

        }


        doc.addEventListener(
            "focusin",
            focusChanged
        );

        doc.addEventListener(
            "focusout",
            () => setTimeout(focusChanged, 0)
        );

        mobile.addEventListener(
            "change",
            adapt
        );

        adapt();

    }


    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            start,
            { once: true }
        );

    } else {

        start();

    }

})();