document.addEventListener("DOMContentLoaded", function () {
    // 1. Risk Category Distribution Chart
    const riskCtx = document.getElementById("riskDistributionChart");
    if (riskCtx) {
        const riskData = JSON.parse(riskCtx.getAttribute("data-chart-values") || "[]");
        const riskLabels = JSON.parse(riskCtx.getAttribute("data-chart-labels") || "[]");
        new Chart(riskCtx, {
            type: "doughnut",
            data: {
                labels: riskLabels,
                datasets: [{
                    data: riskData,
                    backgroundColor: ["#10B981", "#F59E0B", "#EF4444"],
                    borderColor: "rgba(8, 15, 27, 0.8)",
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: { color: "#94A3B8", font: { family: "Plus Jakarta Sans" } }
                    }
                }
            }
        });
    }

    // 2. Monthly Trend Chart
    const trendCtx = document.getElementById("monthlyTrendChart");
    if (trendCtx) {
        const trendData = JSON.parse(trendCtx.getAttribute("data-chart-values") || "[]");
        const trendLabels = JSON.parse(trendCtx.getAttribute("data-chart-labels") || "[]");
        new Chart(trendCtx, {
            type: "line",
            data: {
                labels: trendLabels,
                datasets: [{
                    label: "Assessments Count",
                    data: trendData,
                    fill: true,
                    backgroundColor: "rgba(59, 130, 246, 0.15)",
                    borderColor: "#3B82F6",
                    tension: 0.4,
                    pointBackgroundColor: "#3B82F6"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#94A3B8" } },
                    y: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#94A3B8", stepSize: 1 } }
                },
                plugins: {
                    legend: { display: false }
                }
            }
        });
    }

    // 3. Industry Comparison Chart
    const indCtx = document.getElementById("industryComparisonChart");
    if (indCtx) {
        const indData = JSON.parse(indCtx.getAttribute("data-chart-values") || "[]");
        const indLabels = JSON.parse(indCtx.getAttribute("data-chart-labels") || "[]");
        new Chart(indCtx, {
            type: "bar",
            data: {
                labels: indLabels,
                datasets: [{
                    label: "Average Risk Score",
                    data: indData,
                    backgroundColor: "rgba(16, 185, 129, 0.65)",
                    borderColor: "#10B981",
                    borderWidth: 1,
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { grid: { display: false }, ticks: { color: "#94A3B8" } },
                    y: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#94A3B8" }, min: 0, max: 100 }
                },
                plugins: {
                    legend: { display: false }
                }
            }
        });
    }

    // 4. Factor Exposure Radar Chart
    const factorCtx = document.getElementById("factorExposureChart");
    if (factorCtx) {
        const factorData = JSON.parse(factorCtx.getAttribute("data-chart-values") || "[]");
        const factorLabels = JSON.parse(factorCtx.getAttribute("data-chart-labels") || "[]");
        new Chart(factorCtx, {
            type: "radar",
            data: {
                labels: factorLabels,
                datasets: [{
                    label: "Average Weight Contribution",
                    data: factorData,
                    backgroundColor: "rgba(59, 130, 246, 0.2)",
                    borderColor: "#3B82F6",
                    pointBackgroundColor: "#3B82F6"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    r: {
                        angleLines: { color: "rgba(255,255,255,0.1)" },
                        grid: { color: "rgba(255,255,255,0.1)" },
                        pointLabels: { color: "#94A3B8", font: { size: 10 } },
                        ticks: { display: false }
                    }
                },
                plugins: {
                    legend: { display: false }
                }
            }
        });
    }
});
