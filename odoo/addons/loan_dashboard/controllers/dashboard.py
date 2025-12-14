import calendar
from odoo import fields, http
from collections import defaultdict
from datetime import datetime, timedelta
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)

class LoanDashboardController(http.Controller):

    @http.route('/loan_dashboard/data', type='json', auth='user')
    def get_dashboard_data(self, period=None, gestor_id=None):
        """Obtiene datos de liquidación diaria y mensual, recaudación por gestor y la lista de morosos actuales."""
        _logger.info(f"Obteniendo datos del dashboard para el periodo: {period} y gestor: {gestor_id}")

        if not period:
            return {'error': 'Falta el parámetro periodo'}

        today = fields.Date.today()

        # 🔹 Definir `start_date` y `end_date` según el periodo
        if period == 'Diario':
            period_start_date = today
            period_end_date = today
        elif period == 'Semanal':
            period_start_date = today - timedelta(days=today.weekday())  # Lunes de la semana actual
            period_end_date = period_start_date + timedelta(days=6)  # Domingo de la semana actual
        elif period == 'Mensual':
            period_start_date = today.replace(day=1)  # Primer día del mes
            last_day = calendar.monthrange(today.year, today.month)[1]  # Último día del mes
            period_end_date = today.replace(day=last_day)
        elif period == 'Anual':
            period_start_date = today.replace(month=1, day=1)  # 1 de enero
            period_end_date = today.replace(month=12, day=31)  # 31 de diciembre
        else:
            return {'error': 'Periodo no soportado'}

        try:
            _logger.info(f"Buscando pagos desde {period_start_date} hasta {period_end_date} para periodo {period}")

            if gestor_id:
                domain = [
                    ('payment_date', '>=', period_start_date),
                    ('payment_date', '<=', period_end_date),
                    ('partner_salesperson', '=', gestor_id) ] 
            else:
                domain = [
                    ('payment_date', '>=', period_start_date),
                    ('payment_date', '<=', period_end_date)
                ]
            
           

            payments = request.env['loan.payment'].search(domain)

            _logger.info(f"Total de pagos encontrados: {len(payments)}")

            # ✅ **Función para redondear valores a 1 decimal**
            def round1(value):
                return round(value, 1) if value else 0.0

            # 💰 **Cálculo de Liquidación Diaria**
            liquidacion_diaria = {
                'total_due': round1(sum(p.payment_amount for p in payments if p.payment_period == 'daily')),
                'collected_cash': round1(
                    sum(p.paid_amount for p in payments if p.payment_met == 'cash' and p.payment_period == 'daily')
                    + sum(p.paid_amount_cash for p in payments if p.payment_met == 'mixto' and p.payment_period == 'daily')
                ),
                'collected_deposits': round1(
                    sum(p.paid_amount for p in payments if p.payment_met in ['bbva', 'interbank', 'bcn', 'plin', 'yape'] and p.payment_period == 'daily')
                    + sum(p.paid_amount_transferencia for p in payments if p.payment_met == 'mixto' and p.payment_period == 'daily')
                ),
                'total_collected': round1(
                    sum(p.paid_amount for p in payments if p.payment_period == 'daily')
                    + sum(p.paid_amount_cash + p.paid_amount_transferencia for p in payments if p.payment_met == 'mixto' and p.payment_period == 'daily')
                ),
            }

            liquidacion_diaria['progress_percentage'] = round1(
                (liquidacion_diaria['total_collected'] / liquidacion_diaria['total_due']) * 100
                if liquidacion_diaria['total_due'] else 0
            )

            # 💰 **Cálculo de Liquidación Mensual**
            liquidacion_mensual = {
                'total_due': round1(sum(p.loan_profit + p.loan_capital for p in payments if p.payment_period == 'monthly')),
                'total_collected': round1(
                    sum(p.capital_paid + p.interest_paid for p in payments if p.payment_period == 'monthly')
                    + sum(p.capital_paid_cash + p.interest_paid_cash for p in payments if p.payment_met == 'cash' and p.payment_period == 'monthly')
                    + sum(p.capital_paid_transferencia + p.interest_paid_transferencia for p in payments if p.payment_met == 'mixto' and p.payment_period == 'monthly')
                ),
                'collected_cash': round1(
                    sum(p.capital_paid + p.interest_paid for p in payments if p.payment_met == 'cash' and p.payment_period == 'monthly')
                    + sum(p.capital_paid_cash + p.interest_paid_cash for p in payments if p.payment_met == 'mixto' and p.payment_period == 'monthly')
                ),
                'collected_deposits': round1(
                    sum(p.capital_paid + p.interest_paid for p in payments if p.payment_met in ['bbva', 'interbank', 'bcn'] and p.payment_period == 'monthly')
                    + sum(p.capital_paid_transferencia + p.interest_paid_transferencia for p in payments if p.payment_met == 'mixto' and p.payment_period == 'monthly')
                ),
            }

            liquidacion_mensual['progress_percentage'] = round1(
                (liquidacion_mensual['total_collected'] / liquidacion_mensual['total_due']) * 100
                if liquidacion_mensual['total_due'] else 0
            )


            # 📌 **Lista de Morosos Actuales**
            morosos = request.env['loan.payment'].search([
                ('date_status', '=', 'late'),
                '|',
                ('payment_met', '=', False),
                ('payment_met', 'not in', ['cash', 'bbva', 'interbank', 'bcn', 'plin', 'yape'])
            ])

            # 📌 Obtener lista de morosos únicos
            morosos_unicos = {}
            for m in morosos:
                loan_name = m.loan_id.name
                if loan_name not in morosos_unicos:
                    morosos_unicos[loan_name] = {
                        'index': len(morosos_unicos) + 1,
                        'loan_name': loan_name,
                        'loan_type': 'Diario' if m.loan_id.payment_period == 'daily' else 'Mensual',
                        'days_late': (today - m.payment_date).days if m.payment_date else 0,
                        'client': m.loan_id.partner_id.name
                    }

            # 📌 Convertir diccionario a lista
            morosos_data = list(morosos_unicos.values())

            _logger.info(f"Liquidación diaria: {liquidacion_diaria}")
            _logger.info(f"Liquidación mensual: {liquidacion_mensual}")

            return {
                'liquidacionDiaria': liquidacion_diaria,
                'liquidacionMensual': liquidacion_mensual,
                'morosos': morosos_data
            }

        except Exception as e:
            _logger.error(f"Error en /loan_dashboard/data: {str(e)}", exc_info=True)
            return {'error': str(e)}


    @http.route('/loan_dashboard/filtered_data', type='json', auth='user')
    def get_filtered_data(self, start_date=None, end_date=None):
        """Obtiene datos filtrados por fecha para los gráficos de línea, agrupados por mes o día."""
        _logger.info(f"Obteniendo datos filtrados desde {start_date} hasta {end_date}")

        if not start_date or not end_date:
            return {'error': 'Faltan los parámetros start_date o end_date'}

        try:
            start_date = fields.Date.from_string(start_date)
            end_date = fields.Date.from_string(end_date)

            _logger.info(f"Fechas del DatePicker: start_date={start_date}, end_date={end_date}")

            # 🔹 Determinar si se agrupará por mes o por día
            agrupar_por_mes = start_date.strftime('%Y-%m') != end_date.strftime('%Y-%m')

            # 🔹 Obtener todos los pagos en el rango de fechas
            pagos_filtrados = request.env['loan.payment'].search([
                ('payment_date', '>=', start_date),
                ('payment_date', '<=', end_date)
            ])

            # 🔹 Obtener todos los préstamos en el rango de fechas
            prestamos_filtrados = request.env['loan.management'].search([
                ('start_date', '>=', start_date),
                ('start_date', '<=', end_date)
            ])

            # 🔹 Agrupar datos de pagos (Morosos)
            pagos_por_tiempo = defaultdict(lambda: {'count': 0, 'amount': 0.0})

            for pago in pagos_filtrados:
                clave = pago.payment_date.strftime('%Y-%m' if agrupar_por_mes else '%d-%m-%Y')
                pagos_por_tiempo[clave]['count'] += 1
                pagos_por_tiempo[clave]['amount'] += pago.paid_amount

            # 🔹 Agrupar datos de préstamos (Evolución de Préstamos)
            prestamos_por_tiempo = defaultdict(int)

            for prestamo in prestamos_filtrados:
                clave = prestamo.start_date.strftime('%Y-%m' if agrupar_por_mes else '%d-%m-%Y')
                prestamos_por_tiempo[clave] += 1

            # 🔹 Cálculo de Recaudación por Gestor
            gestores = {}

            for pago in pagos_filtrados:
                gestor = pago.loan_id.partner_salesperson.name if pago.loan_id.partner_salesperson else "Sin Gestor"

                if gestor not in gestores:
                    gestores[gestor] = 0

                # Verificar si el préstamo es mensual o diario y calcular el monto correcto
                if pago.loan_id.payment_period == 'monthly':
                    monto = pago.capital_paid + pago.interest_paid
                else:  # Si es diario, se usa paid_amount_total
                    monto = pago.paid_amount_total

                gestores[gestor] += round(monto, 2)
            # 🔹 Crear listas ordenadas de etiquetas y datos
            labels = sorted(set(pagos_por_tiempo.keys()) | set(prestamos_por_tiempo.keys()))

            labels_formateados = [
                datetime.strptime(mes, '%Y-%m' if agrupar_por_mes else '%d-%m-%Y').strftime('%B %Y' if agrupar_por_mes else '%d-%m-%Y')
                for mes in labels
            ]

            data_morosos = [pagos_por_tiempo[mes]['count'] for mes in labels]
            data_evolucion_prestamos = [prestamos_por_tiempo[mes] for mes in labels]

            # 🔹 Diccionarios de respuesta
            morosos_por_fecha = {
                'labels': labels_formateados,
                'data': data_morosos,
                'label': "Cantidad de Morosos",
                'color': "#dc3545",
                'bgColor': "rgba(220,53,69,0.2)"
            }

            evolucion_prestamos = {
                'labels': labels_formateados,
                'data': data_evolucion_prestamos,
                'label': "Evolución de Préstamos",
                'color': "#007bff",
                'bgColor': "rgba(0,123,255,0.2)"
            }

            recaudacion_por_gestor = {
                'labels': list(gestores.keys()),
                'data': list(gestores.values()),
                'label': "Monto Recaudado por Gestor",
                'backgroundColors': ["#28a745", "#ffc107", "#dc3545", "#17a2b8", "#6610f2"]
            }

            return {
                'morososPorFecha': morosos_por_fecha,
                'evolucionPrestamos': evolucion_prestamos,
                'recaudacionPorGestor': recaudacion_por_gestor
            }

        except Exception as e:
            _logger.error(f"Error en /loan_dashboard/filtered_data: {str(e)}", exc_info=True)
            return {'error': str(e)}

    @http.route('/loan_dashboard/filtered_movements', type='json', auth='user')
    def get_filtered_movements(self, start_date=None, end_date=None):
        """Obtiene ingresos y egresos de la caja + recaudación de préstamos diarios y mensuales en el rango de fechas."""
        _logger.info(f"Obteniendo movimientos de caja y recaudación de préstamos desde {start_date} hasta {end_date}")

        if not start_date or not end_date:
            return {'error': 'Faltan los parámetros start_date o end_date'}

        try:
            start_date = fields.Date.from_string(start_date)
            end_date = fields.Date.from_string(end_date)

            _logger.info(f"Rango de fechas: {start_date} - {end_date}")

            # 🔹 Buscar movimientos de caja dentro del rango de fechas
            movimientos = request.env['mi_modulo.movimientocaja'].search([
                ('fecha', '>=', start_date),
                ('fecha', '<=', end_date)
            ])

           # 🔹 Mapear valores de BD a los nombres visibles
            tipo_movimiento_map = {
                'ingreso_efectivo': 'Ingreso Efectivo',
                'egreso_efectivo': 'Egreso Efectivo',
                'ingreso_transferencia': 'Ingreso Transferencia',
                'egreso_transferencia': 'Egreso Transferencia',
                'transferencia_efectivo': 'Transferencia (Efectivo)',
                'transferencia_bancaria': 'Transferencia (Bancaria)'
            }

            # 🔹 Inicializar los montos con 0.0
            tipos_movimiento = {nombre: 0.0 for nombre in tipo_movimiento_map.values()}

            # 🔹 Sumar los montos correctamente
            for movimiento in movimientos:
                tipo_mostrado = tipo_movimiento_map.get(movimiento.tipo)  # Convertir clave BD a nombre visible
                if tipo_mostrado:
                    tipos_movimiento[tipo_mostrado] += movimiento.monto

            from collections import defaultdict
            from datetime import datetime

            recaudacion_prestamos_mensuales = defaultdict(float)
            recaudacion_prestamos_diarios = defaultdict(float)

            # 🔹 Obtener todos los pagos en el rango de fechas
            pagos_filtrados = request.env['loan.payment'].search([
                ('payment_date', '>=', start_date),
                ('payment_date', '<=', end_date)
            ])

            # 🔹 Agrupar por mes si hay más de un mes en el rango
            multi_month = start_date.month != end_date.month or start_date.year != end_date.year

            for pago in pagos_filtrados:
                if multi_month:
                    fecha_key = pago.payment_date.strftime('%B %Y')  # Ej: "Febrero 2024"
                else:
                    fecha_key = pago.payment_date.strftime('%Y-%m-%d')  # Ej: "2025-02-15"

                if pago.loan_id.payment_period == 'monthly':
                    monto = pago.capital_paid + pago.interest_paid
                    recaudacion_prestamos_mensuales[fecha_key] += round(monto, 2)
                else:  # Préstamo diario
                    monto = pago.paid_amount_total
                    recaudacion_prestamos_diarios[fecha_key] += round(monto, 2)

            # 🔹 Ordenar correctamente los meses
            def ordenar_fechas(fecha):
                try:
                    return datetime.strptime(fecha, "%B %Y")  # "Febrero 2024"
                except ValueError:
                    return datetime.strptime(fecha, "%Y-%m-%d")  # "2025-02-15"

            fechas_mensuales = sorted(recaudacion_prestamos_mensuales.keys(), key=ordenar_fechas)
            fechas_diarias = sorted(recaudacion_prestamos_diarios.keys(), key=ordenar_fechas)

            # 🔹 Datos finales para los gráficos
            ingresos_vs_egresos = {
                'labels': list(tipos_movimiento.keys()),
                'data': list(tipos_movimiento.values()),
                'label': "Ingresos vs Egresos",
                'backgroundColors': ["#28a745", "#dc3545", "#17a2b8", "#ffc107", "#6610f2", "#6f42c1"]
            }

            recaudacion_prestamos_mensuales_por_fecha = {
                'labels': fechas_mensuales,
                'data': [recaudacion_prestamos_mensuales[fecha] for fecha in fechas_mensuales],
                'label': "Recaudación de Préstamos Mensuales",
                'borderColor': "#007bff",
                'fill': True,
                'backgroundColor': "rgba(0, 123, 255, 0.2)"
            }

            recaudacion_prestamos_diarios_por_fecha = {
                'labels': fechas_diarias,
                'data': [recaudacion_prestamos_diarios[fecha] for fecha in fechas_diarias],
                'label': "Recaudación de Préstamos Diarios",
                'borderColor': "#28a745",
                'fill': True,
                'backgroundColor': "rgba(40, 167, 69, 0.2)"
            }

            return {
                'ingresosVsEgresos': ingresos_vs_egresos,
                'recaudacionPrestamosMensualesPorFecha': recaudacion_prestamos_mensuales_por_fecha,
                'recaudacionPrestamosDiariosPorFecha': recaudacion_prestamos_diarios_por_fecha
            }

        except Exception as e:
            _logger.error(f"Error en /loan_dashboard/filtered_movements: {str(e)}", exc_info=True)
            return {'error': str(e)}

    @http.route('/loan_dashboard/kpis', type='json', auth='user')
    def get_kpis(self, period=None):
        """Obtiene KPIs dinámicos según el período seleccionado (Diario, Semanal, Mensual o Anual)."""
        _logger.info(f"Obteniendo KPIs para el periodo: {period}")

        if not period:
            return {'error': 'Falta el parámetro periodo'}

        today = fields.Date.today()

        # 🔹 Definir `start_date` y `end_date` del período actual
        if period == 'Diario':
            period_start_date = today
            period_end_date = today
            prev_start_date = today - timedelta(days=1)
            prev_end_date = prev_start_date
        elif period == 'Semanal':
            period_start_date = today - timedelta(days=today.weekday())  # Lunes de la semana actual
            period_end_date = period_start_date + timedelta(days=6)  # Domingo de la semana actual
            prev_start_date = period_start_date - timedelta(days=7)  # Semana anterior
            prev_end_date = period_end_date - timedelta(days=7)
        elif period == 'Mensual':
            period_start_date = today.replace(day=1)  # Primer día del mes actual
            last_day = calendar.monthrange(today.year, today.month)[1]  # Último día del mes
            period_end_date = today.replace(day=last_day)
            prev_start_date = (today.replace(day=1) - timedelta(days=1)).replace(day=1)  # Primer día del mes anterior
            prev_end_date = prev_start_date.replace(day=calendar.monthrange(prev_start_date.year, prev_start_date.month)[1])  # Último día del mes anterior
        elif period == 'Anual':
            period_start_date = today.replace(month=1, day=1)  # 1 de enero del año actual
            period_end_date = today.replace(month=12, day=31)  # 31 de diciembre del año actual
            prev_start_date = today.replace(year=today.year - 1, month=1, day=1)  # 1 de enero del año anterior
            prev_end_date = today.replace(year=today.year - 1, month=12, day=31)  # 31 de diciembre del año anterior
        else:
            return {'error': 'Periodo no soportado'}

        try:
            # 🔹 Obtener datos del período actual y anterior
            def get_count(model, domain):
                return request.env[model].search_count(domain)
            
            def get_unique_clients(payment_period=None):
                domain = [('start_date', '>=', period_start_date), ('start_date', '<=', period_end_date)]
                if payment_period:
                    domain.append(('payment_period', '=', payment_period))
                clients = request.env['loan.management'].search(domain).mapped('partner_id')
                return len(set(clients.ids))

            kpi_data = {
                "Préstamos Totales": get_count('loan.management', [('start_date', '>=', period_start_date), ('start_date', '<=', period_end_date)]),
                "Préstamos Mensuales": get_count('loan.management', [('start_date', '>=', period_start_date), ('start_date', '<=', period_end_date), ('payment_period', '=', 'monthly')]),
                "Préstamos Diarios": get_count('loan.management', [('start_date', '>=', period_start_date), ('start_date', '<=', period_end_date), ('payment_period', '=', 'daily')]),
                "Préstamos Refinanciados": get_count('loan.management', [('start_date', '>=', period_start_date), ('start_date', '<=', period_end_date), ('loan_status', '=', 'refinanced')]),
                "Préstamos Renovados": get_count('loan.management', [('start_date', '>=', period_start_date), ('start_date', '<=', period_end_date), ('loan_status', '=', 'renewed')]),
                "Préstamos en Mora": get_count('loan.payment', [('date_status', '=', 'late'), ('payment_date', '>=', period_start_date), ('payment_date', '<=', period_end_date)]),
                "Total Clientes": get_unique_clients(),
                "Total Clientes Mensuales": get_unique_clients('monthly'),
                "Total Clientes Diarios": get_unique_clients('daily'),
            }

            # 🔹 Obtener datos del período anterior
            prev_kpi_data = {
                key: get_count('loan.management', [('start_date', '>=', prev_start_date), ('start_date', '<=', prev_end_date)])
                for key in kpi_data
            }

            # 🔹 Calcular la tendencia (%)
            def calculate_trend(current, previous):
                if previous == 0:
                    return 100 if current > 0 else 0
                return round(((current - previous) / previous) * 100, 1)

            kpis = [
                {
                    "title": key,
                    "value": kpi_data[key],
                    "trend": calculate_trend(kpi_data[key], prev_kpi_data[key]),
                    "icon": "fa-chart-bar",
                    "color": "#28a745" if calculate_trend(kpi_data[key], prev_kpi_data[key]) >= 0 else "#dc3545"
                }
                for key in kpi_data
            ]

            _logger.info(f"KPIs generados: {kpis}")

            return {"kpis": kpis}

        except Exception as e:
            _logger.error(f"Error en /loan_dashboard/kpis: {str(e)}", exc_info=True)
            return {'error': str(e)}
