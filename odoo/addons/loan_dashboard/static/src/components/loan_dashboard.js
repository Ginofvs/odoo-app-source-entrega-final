/** @odoo-module */
import { registry } from "@web/core/registry";
import { KpiCard } from "./kpi_card/kpi_card";
import { ChartPie } from "./chart_pie/chart_pie";
import { ChartLine } from "./chart_line/chart_line";
import { ChartBar } from "./chart_bar/chart_bar";
import { useService } from "@web/core/utils/hooks"; // ✅ Importar useService

const { Component, onWillStart, useState } = owl;

export class LoanDashboard extends Component {
  static template = "loan_dashboard.LoanDashboard";
  static components = { KpiCard, ChartPie, ChartLine, ChartBar };

  setup() {
    this.rpc = useService("rpc");

    // Estado inicial
    this.state = useState({
      selectedPeriod: "Mensual",
      selectedGestor: "", // "" = Todos los gestores
      startDate: new Date("2025-02-01"),
      endDate: new Date("2025-03-31"),
      start_date_recaudacion: new Date("2025-02-01"),
      end_date_recaudacion: new Date("2025-03-31"),
      liquidacionDiaria: {},
      liquidacionMensual: {},
      morosos: [],
      recaudacionPorGestor: {
        labels: [],
        data: [],
        label: "Monto Recaudado por Gestor",
        backgroundColors: [],
      },
      ingresos_vs_egresos: {
        labels: [],
        data: [],
        label: "Ingresos vs Egresos",
        backgroundColors: [],
      },
      pieChartDataDiario: {
        labels: ["Avance", "Restante"],
        data: [0, 100],
        backgroundColors: ["#28a745", "#dc3545"],
      },
      pieChartDataMensual: {
        labels: ["Avance", "Restante"],
        data: [0, 100],
        backgroundColors: ["#007bff", "#dc3545"],
      },
      morososPorFecha: {
        labels: [],
        data: [],
        label: "Cantidad de Morosos",
        color: "#dc3545",
        bgColor: "rgba(220,53,69,0.2)",
      },
      evolucionPrestamos: {
        labels: [],
        data: [],
        label: "Evolución de Préstamos",
        color: "#007bff",
        bgColor: "rgba(0,123,255,0.2)",
      },
      recaudacion_prestamos_mensuales_por_fecha: {
        labels: [],
        data: [],
        label: "Recaudación Mensual",
        color: "#007bff",
        bgColor: "rgba(0,123,255,0.2)",
      },
      recaudacion_prestamos_diarios_por_fecha: {
        labels: [],
        data: [],
        label: "Recaudación Diaria",
        color: "#28a745",
        bgColor: "rgba(40,167,69,0.2)",
      },
    });

    // Al iniciar, cargamos todos los datos
    onWillStart(async () => {
      await this.fetchDashboardData(
        this.state.selectedPeriod,
        this.state.selectedGestor
      );
      await this.fetchChartData();
      await this.fetchRecaudacionData();
      await this.fetchKpis();
    });

    this.kpis = [];
  }

  // Carga la sección de liquidación (diaria/mensual) filtrada por gestor
  fetchDashboardData = async (period, gestor_id) => {
    try {
      const data = await this.rpc("/loan_dashboard/data", {
        period,
        gestor_id,
      });
      this.state.liquidacionDiaria = data.liquidacionDiaria || {};
      this.state.liquidacionMensual = data.liquidacionMensual || {};
      // Actualizar pie charts
      this.state.pieChartDataDiario = {
        labels: ["Avance", "Restante"],
        data: [
          this.state.liquidacionDiaria.progress_percentage || 0,
          100 - (this.state.liquidacionDiaria.progress_percentage || 0),
        ],
        backgroundColors: ["#28a745", "#dc3545"],
      };
      this.state.pieChartDataMensual = {
        labels: ["Avance", "Restante"],
        data: [
          this.state.liquidacionMensual.progress_percentage || 0,
          100 - (this.state.liquidacionMensual.progress_percentage || 0),
        ],
        backgroundColors: ["#007bff", "#dc3545"],
      };
      this.state.morosos = [...data.morosos];
      this.render();
    } catch (e) {
      console.error("Error fetchDashboardData:", e);
    }
  };

  // Cambio de gestor
  selectGestor = async (gestor) => {
    this.state.selectedGestor = gestor;
    await this.fetchDashboardData(this.state.selectedPeriod, gestor);
  };

  // Cambio de periodo
  selectPeriod = async (period) => {
    this.state.selectedPeriod = period;
    await this.fetchDashboardData(period, this.state.selectedGestor);
    await this.fetchKpis();
  };

  // KPIs
  fetchKpis = async () => {
    try {
      const { kpis } = await this.rpc("/loan_dashboard/kpis", {
        period: this.state.selectedPeriod,
      });
      this.kpis = kpis.map((k) => ({
        title: k.title,
        value: k.value,
        icon: k.icon,
        color: k.color,
        trend: k.trend,
      }));
      this.render();
    } catch (e) {
      console.error("Error fetchKpis:", e);
    }
  };

  // Datos de evolución (línea)
  fetchChartData = async () => {
    try {
      const params = {
        start_date: this.state.startDate.toISOString().split("T")[0],
        end_date: this.state.endDate.toISOString().split("T")[0],
      };
      const data = await this.rpc("/loan_dashboard/filtered_data", params);
      this.state.morososPorFecha = {
        ...data.morososPorFecha,
        labels: [...data.morososPorFecha.labels],
        data: [...data.morososPorFecha.data],
      };
      this.state.evolucionPrestamos = {
        ...data.evolucionPrestamos,
        labels: [...data.evolucionPrestamos.labels],
        data: [...data.evolucionPrestamos.data],
      };
      this.state.recaudacionPorGestor =
        data.recaudacionPorGestor || this.state.recaudacionPorGestor;
      this.render();
    } catch (e) {
      console.error("Error fetchChartData:", e);
    }
  };

  // Recaudacion por fechas
  fetchRecaudacionData = async () => {
    try {
      const params = {
        start_date: this.state.start_date_recaudacion
          .toISOString()
          .split("T")[0],
        end_date: this.state.end_date_recaudacion.toISOString().split("T")[0],
      };
      const data = await this.rpc("/loan_dashboard/filtered_movements", params);
      this.state.recaudacion_prestamos_mensuales_por_fecha = {
        ...data.recaudacionPrestamosMensualesPorFecha,
        labels: [...data.recaudacionPrestamosMensualesPorFecha.labels],
        data: [...data.recaudacionPrestamosMensualesPorFecha.data],
      };
      this.state.recaudacion_prestamos_diarios_por_fecha = {
        ...data.recaudacionPrestamosDiariosPorFecha,
        labels: [...data.recaudacionPrestamosDiariosPorFecha.labels],
        data: [...data.recaudacionPrestamosDiariosPorFecha.data],
      };
      this.state.ingresos_vs_egresos =
        data.ingresosVsEgresos || this.state.ingresos_vs_egresos;
      this.render();
    } catch (e) {
      console.error("Error fetchRecaudacionData:", e);
    }
  };

  // Handlers de fecha
  onChangeStartDate = (e) => {
    this.state.startDate = new Date(e.target.value);
  };
  onChangeEndDate = (e) => {
    this.state.endDate = new Date(e.target.value);
  };
  onChangeStartDateRecaudacion = (e) => {
    this.state.start_date_recaudacion = new Date(e.target.value);
  };
  onChangeEndDateRecaudacion = (e) => {
    this.state.end_date_recaudacion = new Date(e.target.value);
  };
}

registry.category("actions").add("loan.dashboard", LoanDashboard);
