/** @odoo-module */
import { Component, useRef, onMounted, onWillStart, onWillUpdateProps } from "@odoo/owl";
import { loadJS } from "@web/core/assets";

export class ChartLine extends Component {
    static template = "loan_dashboard.ChartLine";

    setup() {
        this.chartRef = useRef("chart");
        this.chartInstance = null; // Guardar la instancia del gráfico

        onWillStart(async () => {
            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js");
            await loadJS("https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels@2.0.0");
        });

        onMounted(() => this.renderChart());

        // 🔹 Se ejecuta antes de recibir nuevos props
        onWillUpdateProps((nextProps) => this.updateChart(nextProps.chartData));
    }

    renderChart() {
        if (!this.chartRef.el || !this.props.chartData) return;

        // Si ya hay un gráfico, primero lo destruimos
        if (this.chartInstance) {
            this.chartInstance.destroy();
        }

        // 🔥 Creamos un nuevo gráfico con los datos actuales
        this.chartInstance = new Chart(this.chartRef.el, {
            type: "line",
            data: {
                labels: this.props.chartData.labels,
                datasets: [{
                    label: this.props.chartData.label,
                    data: this.props.chartData.data,
                    borderColor: this.props.chartData.color,
                    backgroundColor: this.props.chartData.bgColor,
                    fill: true,
                    pointBackgroundColor: this.props.chartData.color,
                    pointBorderColor: "#fff",
                    pointRadius: 5,
                    pointHoverRadius: 7
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'top' },
                    datalabels: {
                        anchor: "end",
                        align: "top",
                        color: "#333",
                        font: { weight: "bold", size: 12 },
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

        console.log("🔄 Actualizando gráfico con nuevos datos...", newChartData);

        // 🔄 Actualiza los datos del gráfico sin necesidad de destruirlo
        this.chartInstance.data.labels = [...newChartData.labels];
        this.chartInstance.data.datasets[0].data = [...newChartData.data];
        this.chartInstance.data.datasets[0].label = newChartData.label;
        this.chartInstance.data.datasets[0].borderColor = newChartData.color;
        this.chartInstance.data.datasets[0].backgroundColor = newChartData.bgColor;

        this.chartInstance.update(); // 🔥 Esto fuerza el re-render sin destruir
    }
}
