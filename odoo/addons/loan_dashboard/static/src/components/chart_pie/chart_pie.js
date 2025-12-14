/** @odoo-module */
import { Component, useRef, onMounted, onWillStart, onWillUpdateProps } from "@odoo/owl";
import { loadJS } from "@web/core/assets";

export class ChartPie extends Component {
    static template = "loan_dashboard.ChartPie";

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
            type: "pie",
            data: {
                labels: this.props.chartData.labels,
                datasets: [{
                    data: this.props.chartData.data,
                    backgroundColor: this.props.chartData.backgroundColors
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'top' },
                    datalabels: {
                        color: "#fff",
                        font: { weight: "bold", size: 14 },
                        formatter: (value, ctx) => `${ctx.chart.data.labels[ctx.dataIndex]}: ${value}%`,
                        anchor: "center",
                        align: "center"
                    }
                }
            },
            plugins: [ChartDataLabels]
        });
    }

    updateChart(newChartData) {
        if (!this.chartInstance || !newChartData) return;

        console.log("🔄 Actualizando gráfico de pastel...", newChartData);

        this.chartInstance.data.labels = [...newChartData.labels];
        this.chartInstance.data.datasets[0].data = [...newChartData.data];
        this.chartInstance.data.datasets[0].backgroundColor = newChartData.backgroundColors;

        this.chartInstance.update();
    }
}
