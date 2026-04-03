document.addEventListener("DOMContentLoaded", () => {
    const charts = document.querySelectorAll(".chart");
    const palette = [
        "#bd5d38",
        "#385f71",
        "#d1a054",
        "#5a7d4d",
        "#8e5a8a",
        "#b95c66",
        "#7e6f5e",
    ];
    const namespace = "http://www.w3.org/2000/svg";

    const createSvgNode = (tag, attributes = {}) => {
        const node = document.createElementNS(namespace, tag);
        Object.entries(attributes).forEach(([key, value]) => {
            node.setAttribute(key, String(value));
        });
        return node;
    };

    const createTextNode = (x, y, text, className, anchor = "start") => {
        const node = createSvgNode("text", {
            x,
            y,
            class: className,
            "text-anchor": anchor,
        });
        node.textContent = text;
        return node;
    };

    const renderEmptyState = (container) => {
        container.innerHTML = "";
        const empty = document.createElement("div");
        empty.className = "chart-empty";
        empty.textContent = "Not enough data to draw this chart yet.";
        container.appendChild(empty);
    };

    const renderBarChart = (container, labels, values) => {
        const width = 360;
        const height = 240;
        const padding = { top: 24, right: 16, bottom: 56, left: 24 };
        const svg = createSvgNode("svg", {
            viewBox: `0 0 ${width} ${height}`,
            class: "chart-svg",
            role: "img",
            "aria-label": container.dataset.chartTitle || "Bar chart",
        });
        const maxValue = Math.max(...values, 1);
        const chartHeight = height - padding.top - padding.bottom;
        const chartWidth = width - padding.left - padding.right;
        const slotWidth = chartWidth / values.length;
        const barWidth = Math.min(36, slotWidth * 0.55);

        svg.appendChild(createSvgNode("line", {
            x1: padding.left,
            y1: padding.top + chartHeight,
            x2: width - padding.right,
            y2: padding.top + chartHeight,
            class: "chart-axis",
        }));

        for (let index = 0; index < values.length; index += 1) {
            const value = values[index];
            const barHeight = (value / maxValue) * chartHeight;
            const x = padding.left + (slotWidth * index) + ((slotWidth - barWidth) / 2);
            const y = padding.top + chartHeight - barHeight;

            svg.appendChild(createSvgNode("rect", {
                x,
                y,
                width: barWidth,
                height: Math.max(barHeight, 6),
                rx: 10,
                fill: palette[index % palette.length],
            }));
            svg.appendChild(createTextNode(x + (barWidth / 2), y - 8, value, "chart-value", "middle"));
            svg.appendChild(createTextNode(x + (barWidth / 2), height - 18, labels[index], "chart-label", "middle"));
        }

        container.innerHTML = "";
        container.appendChild(svg);
    };

    const renderLineChart = (container, labels, values) => {
        const width = 360;
        const height = 240;
        const padding = { top: 18, right: 18, bottom: 44, left: 24 };
        const svg = createSvgNode("svg", {
            viewBox: `0 0 ${width} ${height}`,
            class: "chart-svg",
            role: "img",
            "aria-label": container.dataset.chartTitle || "Line chart",
        });
        const maxValue = Math.max(...values, 1);
        const chartWidth = width - padding.left - padding.right;
        const chartHeight = height - padding.top - padding.bottom;
        const stepX = labels.length > 1 ? chartWidth / (labels.length - 1) : chartWidth / 2;

        for (let marker = 0; marker < 4; marker += 1) {
            const y = padding.top + ((chartHeight / 3) * marker);
            svg.appendChild(createSvgNode("line", {
                x1: padding.left,
                y1: y,
                x2: width - padding.right,
                y2: y,
                class: "chart-gridline",
            }));
        }

        const points = values.map((value, index) => {
            const x = padding.left + (stepX * index);
            const y = padding.top + chartHeight - ((value / maxValue) * chartHeight);
            return { x, y, label: labels[index], value };
        });

        const path = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ");
        svg.appendChild(createSvgNode("path", {
            d: path,
            fill: "none",
            stroke: palette[0],
            "stroke-width": 4,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
        }));

        points.forEach((point) => {
            svg.appendChild(createSvgNode("circle", {
                cx: point.x,
                cy: point.y,
                r: 5,
                fill: "#fffaf4",
                stroke: palette[1],
                "stroke-width": 3,
            }));
            svg.appendChild(createTextNode(point.x, height - 16, point.label, "chart-label", "middle"));
        });

        const lastPoint = points[points.length - 1];
        if (lastPoint) {
            svg.appendChild(createTextNode(lastPoint.x, Math.max(lastPoint.y - 12, 18), lastPoint.value, "chart-value", "middle"));
        }

        svg.appendChild(createSvgNode("line", {
            x1: padding.left,
            y1: padding.top + chartHeight,
            x2: width - padding.right,
            y2: padding.top + chartHeight,
            class: "chart-axis",
        }));

        container.innerHTML = "";
        container.appendChild(svg);
    };

    const renderDoughnutChart = (container, labels, values) => {
        const width = 360;
        const height = 240;
        const centerX = 104;
        const centerY = 110;
        const outerRadius = 62;
        const innerRadius = 32;
        const total = values.reduce((sum, value) => sum + value, 0);
        const svg = createSvgNode("svg", {
            viewBox: `0 0 ${width} ${height}`,
            class: "chart-svg",
            role: "img",
            "aria-label": container.dataset.chartTitle || "Doughnut chart",
        });

        let currentAngle = -Math.PI / 2;
        values.forEach((value, index) => {
            const segmentAngle = (value / total) * Math.PI * 2;
            const nextAngle = currentAngle + segmentAngle;
            const x1 = centerX + (outerRadius * Math.cos(currentAngle));
            const y1 = centerY + (outerRadius * Math.sin(currentAngle));
            const x2 = centerX + (outerRadius * Math.cos(nextAngle));
            const y2 = centerY + (outerRadius * Math.sin(nextAngle));
            const largeArc = segmentAngle > Math.PI ? 1 : 0;

            const path = [
                `M ${centerX} ${centerY}`,
                `L ${x1} ${y1}`,
                `A ${outerRadius} ${outerRadius} 0 ${largeArc} 1 ${x2} ${y2}`,
                "Z",
            ].join(" ");

            svg.appendChild(createSvgNode("path", {
                d: path,
                fill: palette[index % palette.length],
            }));

            currentAngle = nextAngle;
        });

        svg.appendChild(createSvgNode("circle", {
            cx: centerX,
            cy: centerY,
            r: innerRadius,
            fill: "#fffaf4",
        }));

        svg.appendChild(createTextNode(centerX, centerY - 2, total, "chart-value", "middle"));
        svg.appendChild(createTextNode(centerX, centerY + 16, "Memories", "chart-label", "middle"));

        labels.forEach((label, index) => {
            const y = 52 + (index * 28);
            svg.appendChild(createSvgNode("rect", {
                x: 196,
                y: y - 11,
                width: 12,
                height: 12,
                rx: 4,
                fill: palette[index % palette.length],
            }));
            svg.appendChild(createTextNode(216, y, `${label} (${values[index]})`, "chart-label"));
        });

        container.innerHTML = "";
        container.appendChild(svg);
    };

    charts.forEach((container) => {
        const rawLabels = container.dataset.chartLabels || "";
        const rawValues = container.dataset.chartValues || "";
        const labels = rawLabels ? rawLabels.split("|").filter(Boolean) : [];
        const values = rawValues ? rawValues.split("|").map((value) => Number(value)).filter((value) => !Number.isNaN(value)) : [];

        if (!labels.length || !values.length || labels.length !== values.length) {
            renderEmptyState(container);
            return;
        }

        const chartType = container.dataset.chartType || "bar";
        if (chartType === "doughnut") {
            renderDoughnutChart(container, labels, values);
            return;
        }

        if (chartType === "line") {
            renderLineChart(container, labels, values);
            return;
        }

        renderBarChart(container, labels, values);
    });
});
