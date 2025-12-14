/** @odoo-module */
import { Component, useRef, onMounted, onWillStart, onWillUpdateProps } from "@odoo/owl";
import { loadJS } from "@web/core/assets";

export class ChartBar extends Component {
    static template = "loan_dashboard.ChartBar";

    setup() {
        this.chartRef = useRef("chart");
        this.chartInstance = null;

        onWillStart(async () => {
            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js");
            await loadJS("https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels@2.0.0");
        });

        onMounted(() => this.renderChart());

        onWillUpdateProps((nextProps) => this.updateChart(nextProps.chartData));
    }

    renderChart() {
        if (!this.chartRef.el || !this.props.chartData) return;

        // Si ya hay un gráfico, primero lo destruimos
        if (this.chartInstance) {
            this.chartInstance.destroy();
        }

        this.chartInstance = new Chart(this.chartRef.el, {
            type: "bar",
            data: {
                labels: this.props.chartData.labels,
                datasets: [{
                    label: this.props.chartData.label,
                    data: this.props.chartData.data,
                    backgroundColor: this.props.chartData.backgroundColors,
                    borderColor: "#333",
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    datalabels: {
                        anchor: "center",
                        align: "center",
                        color: "#fff",
                        font: { weight: "bold", size: 14 },
                        formatter: (value) => value
                    }
                },
                scales: {
                    y: { beginAtZero: true },
                    x: { ticks: { autoSkip: false } }
                }
            },
            plugins: [ChartDataLabels]
        });
    }

    updateChart(newChartData) {
        if (!this.chartInstance || !newChartData) return;

        console.log("🔄 Actualizando gráfico de barras...", newChartData);

        this.chartInstance.data.labels = [...newChartData.labels];
        this.chartInstance.data.datasets[0].data = [...newChartData.data];
        this.chartInstance.data.datasets[0].label = newChartData.label;
        this.chartInstance.data.datasets[0].backgroundColor = newChartData.backgroundColors;

        this.chartInstance.update();
    }
}
