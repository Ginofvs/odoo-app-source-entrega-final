from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from datetime import date, timedelta
import logging

_logger = logging.getLogger(__name__)


class Loan(models.Model):
    _name = 'loan.management'
    _description = 'Gestión de Préstamos'

    # Número de préstamo, usando una secuencia
    name = fields.Char(string="Número de Préstamo", required=True, readonly=True, copy=False, default='Nuevo')

    # --- Campos para la gestión de clientes (individual o grupal) ---
    partner_id = fields.Many2one(
        'res.partner',
        string="Representante",
        required=True, # ¡Siempre es requerido!
        help="Cliente principal asociado al préstamo (individual o uno de los miembros del grupo)."
    )

    group_members_ids = fields.Many2many(
        'res.partner',
        string="Miembros del Grupo",
        help="Lista de clientes asociados a un préstamo grupal."
    )

    # partner_latitude y partner_longitude son related de partner_id
    partner_latitude = fields.Float(
        related='partner_id.partner_latitude',
        string="Latitud (Cliente)",
        readonly=True, # Será readonly ya que es related
        store=True
    )
    partner_longitude = fields.Float(
        related='partner_id.partner_longitude',
        string="Longitud (Cliente)",
        readonly=True, # Será readonly ya que es related
        store=True
    )
    # partner_address es related
    partner_address = fields.Char(
        related='partner_id.street',
        string="Dirección (Cliente)",
        readonly=True, # Será readonly ya que es related
        store=True
    )

    # Campo partner_salesperson sigue siendo directo y editable
    partner_salesperson = fields.Many2one(
        'res.users',
        string="Gestor Asignado",
        store=True,
        help="El gestor de ventas asignado a este préstamo. Se sugiere automáticamente para préstamos individuales."
    )
    # --- Fin campos de cliente ---

    # Método onchange para sugerir el Gestor Asignado y validar partner_id en grupo
    

    loan_type = fields.Selection([
        ('new', 'Nuevo'),
        ('refinanced', 'Refinanciado'),
        ('renewed', 'Renovado'),
    ], string="Tipo de Préstamo", required=True, default='new',
        help="Indica si este préstamo es nuevo, refinanciado o renovado.")

    prestamo_anterior = fields.Many2one(
        'loan.management',
        string="Préstamo Anterior",
        domain="[('id', '!=', id)]",
        help="Selecciona el préstamo previo si éste es refinanciado o renovado."
    )

    total_interest_paid = fields.Float(
        string="Interés a Pagar",
        compute="_compute_total_interest_paid",
        store=True,
    )

    loan_amount = fields.Float(string="Monto del Préstamo", required=True)
    interest_rate = fields.Float(string="Tasa de Interés (%)", required=True, default=0.1)
    real_interest_rate = fields.Float(
        string="Tasa de Interés Real (%)",
        help="Si está presente, se utilizará esta tasa para calcular el monto total a retornar."
    )
    total_amount = fields.Float(string="Monto Total a Retornar", compute='_compute_total_amount', store=True)
    profit = fields.Float(string="Ganancia", compute='_compute_total_amount', store=True)
    current_due = fields.Float(string="Adeudado Actual", compute='_compute_current_due', store=True)
    payment_parts = fields.Integer(string="Número de Pagos", default=1)
    payment_amount = fields.Float(string="Monto por Pago", compute='_compute_payment_amount', store=True)

    start_date = fields.Date(string="Fecha de Inicio", default=fields.Date.today)

    payment_period = fields.Selection([
        ('daily', 'Diario'),
        ('monthly', 'Mensual'),
        ('group', 'Grupal'),
    ], string="Tipo de Periodo", required=True, default='monthly',
        help="Define el tipo de periodo del préstamo: Diario, Mensual o Grupal.")

    first_payment_date = fields.Date(string="Fecha del Primer Abono", compute='_compute_first_payment_date', store=True)
    due_date = fields.Date(string="Fecha de Vencimiento", default= fields.Date.today() + timedelta(days=31) )
    interest_payment_date = fields.Date(
        string='Fecha de pago de interés',
        help='Fecha específica para el pago de interés (solo para frecuencia mensual)'
    )
    loan_status = fields.Selection([
        ('pending', 'Pendiente'),
        ('completed', 'Culminado'),
        ('refinanced', 'Refinanciado'),
        ('renewed', 'Renovado')
    ], string="Estado del Préstamo", compute='_compute_loan_status', store=True,default='pending')

    payment_frequency = fields.Selection([
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('biweekly', 'Quincenal'),
        ('monthly', 'Mensual'),
        ('5_weeks', 'Cada 5 Semanas'),
        ('6_weeks', 'Cada 6 Semanas'),
        ('7_weeks', 'Cada 7 Semanas')
    ], string="Frecuencia de Pagos", required=True)

    payment_ids = fields.One2many('loan.payment', 'loan_id', string="Pagos Relacionados")

    amount_due_today = fields.Float(
        string="Total a Cobrar Hoy",
        compute="_compute_amount_due_today",
        store=True,
        help="Monto total a cobrar hoy, basado en los pagos programados hasta la fecha de hoy."
    )

    total_cash_payments = fields.Float(
        string="Total en Efectivo",
        compute="_compute_total_cash_and_transfer_payments",
        store=True,
        help="Suma de todos los pagos en efectivo realizados hasta la fecha de hoy."
    )
    total_transfer_payments = fields.Float(
        string="Total en Transferencias",
        compute="_compute_total_cash_and_transfer_payments",
        store=True,
        help="Suma de todos los pagos por transferencia realizados hasta la fecha de hoy."
    )

    days_overdue = fields.Integer(
        string="Días de Mora",
        compute='_compute_days_overdue',
        store=True
    )

    # --- Validaciones y Métodos Adicionales ---


    def update_due_dates(self):
        loans = self.search([])
        for loan in loans:
            if loan.payment_ids:
                fechas = [payment.payment_date for payment in loan.payment_ids if payment.payment_date]
                if fechas:
                    max_date = max(fechas)
                    _logger.info(f"Loan {loan.name} - Payment dates: {fechas}, max_date: {max_date}")
                    loan.write({'due_date': max_date})
                else:
                    _logger.info(f"Loan {loan.name} - No valid payment dates found, setting due_date to False")
                    loan.write({'due_date': False})
            else:
                _logger.info(f"Loan {loan.name} - No payments found, setting due_date to False")
                loan.write({'due_date': False})

    @api.depends('payment_ids.payment_date', 'payment_ids.payment_status')
    def _compute_days_overdue(self):
        """Calcula la cantidad de días de mora en base a los pagos vencidos"""
        for loan in self:
            overdue_days = 0
            for payment in loan.payment_ids:
                if payment.payment_status == 'pending' and payment.payment_date and payment.payment_date < date.today():
                    overdue_days += (date.today() - payment.payment_date).days
            loan.days_overdue = overdue_days if overdue_days > 0 else 0

    @api.depends('payment_ids.payment_met', 'payment_ids.paid_amount', 'payment_ids.payment_date')
    def _compute_total_cash_and_transfer_payments(self):
        """Calcula los pagos totales en efectivo y por transferencia."""
        for loan in self:
            total_cash = 0.0
            total_transfer = 0.0
            for payment in loan.payment_ids:
                if payment.payment_status == 'paid' and payment.payment_date and payment.payment_date <= date.today():
                    if payment.payment_met == 'cash':
                        total_cash += payment.paid_amount
                    elif payment.payment_met != 'cash':
                        total_transfer += payment.paid_amount
            loan.total_cash_payments = total_cash
            loan.total_transfer_payments = total_transfer

    @api.depends('payment_ids.payment_date', 'payment_ids.payment_amount', 'payment_ids.loan_capital', 'payment_ids.loan_profit')
    def _compute_amount_due_today(self):
        """Calcula el monto total de pagos a cobrar hasta la fecha de hoy."""
        for loan in self:
            total_due_today = 0.0
            for payment in loan.payment_ids:
                if payment.payment_status == 'pending' and payment.payment_date and payment.payment_date <= date.today():
                    total_due_today += payment.payment_amount
            loan.amount_due_today = total_due_today

    @api.depends('payment_ids.interest_paid')
    def _compute_total_interest_paid(self):
        """Calcula el interés total pagado."""
        for record in self:
            record.total_interest_paid = sum(record.payment_ids.mapped('interest_paid'))

    def _next_valid_payment_date(self, start_date):
        """Devuelve la siguiente fecha válida que no sea domingo."""
        if not isinstance(start_date, date):
            start_date = fields.Date.to_date(start_date)
        while start_date.weekday() == 6: # 6 es domingo
            start_date += timedelta(days=1)
        return start_date

    @api.model
    def create(self, vals):
        """Generar un número de secuencia al crear un préstamo y registrar el desembolso en la caja correspondiente."""
        loan_type = vals.get('loan_type', 'new')
        
        # SECUENCIAS MODIFICADAS (único cambio realizado)
        if vals.get('name', 'Nuevo') in ('Nuevo', False):
            if loan_type == 'refinanced':
                seq_code = 'refinanced.loan'
            elif loan_type == 'renewed':
                seq_code = 'renewed.loan'
            else:
                seq_code = 'loan.management'
            
            sequence = self.env['ir.sequence'].next_by_code(seq_code)
            if not sequence:
                raise UserError(f"No se encontró la secuencia para '{seq_code}'. Configúrala en Ajustes.")
            vals['name'] = sequence
        # FIN DE MODIFICACIÓN

        # Resto del código ORIGINAL (sin cambios)
        if not vals.get('real_interest_rate'):
            vals['real_interest_rate'] = vals.get('interest_rate', 0.0)

        if vals.get('partner_id') and 'partner_salesperson' not in vals:
            partner = self.env['res.partner'].browse(vals['partner_id'])
            if partner.user_id:
                vals['partner_salesperson'] = partner.user_id.id

        loan = super().create(vals)

        prev_id = vals.get('prestamo_anterior')
        if prev_id:
            prev_loan = self.browse(prev_id)
            if prev_loan.exists():
                if loan.loan_type in ('refinanced', 'renewed'):
                    prev_loan.write({'loan_status': loan.loan_type})
                else:
                    _logger.warning(f"Préstamo anterior {prev_loan.name} no se actualiza porque el tipo de préstamo actual no es 'refinanced' ni 'renewed'.")

        caja_tipo = 'mensual' if loan.payment_period == 'monthly' else 'diaria'
        caja = self.env['mi_modulo.caja'].search([('tipo_caja', '=', caja_tipo)], limit=1)
        if not caja:
            raise UserError(f"No se encontró una caja de tipo '{caja_tipo}'. Verifícala en el sistema.")
        caja.movimientos_ids.create({
            'caja_id': caja.id,
            'fecha': fields.Datetime.now(),
            'monto': loan.loan_amount,
            'tipo': 'egreso_efectivo',
            'referencia': f"Desembolso préstamo - {loan.name}",
        })

        loan._generate_payments()

        channel = loan._get_or_create_alert_channel()
        if channel:
            if loan.payment_period == 'group':
                members_names = ", ".join(loan.group_members_ids.mapped('name'))
                body_message = f"Se ha creado un nuevo préstamo grupal: {loan.name} por un monto de {loan.loan_amount} para el grupo: {members_names} con el cliente principal: {loan.partner_id.name}"
            else:
                body_message = f"Se ha creado un nuevo préstamo: {loan.name} por un monto de {loan.loan_amount} para el cliente: {loan.partner_id.name}"

            channel.message_post(
                body=body_message,
                author_id=self.env.ref('base.partner_root').id,
                subject='Nuevo préstamo creado',
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
            )

        return loan

    def _get_or_create_alert_channel(self):
        """Obtiene o crea un canal llamado 'Notificaciones y Alertas'."""
        channel = self.env['discuss.channel'].search([('name', '=', 'Notificaciones y Alertas')], limit=1)
        if not channel:
            channel = self.env['discuss.channel'].create({
                'name': 'Notificaciones y Alertas',
                'channel_type': 'channel',
            })
        return channel

    def _generate_payments(self):
        """Genera pagos usando fecha configurada para interés en mensual y quincenal, y añade las nuevas frecuencias."""
        for record in self:
            record.payment_ids.unlink()

            freq_config = {
                'daily': {'step_days': 1, 'installments': 30},
                'weekly': {'step_days': 7, 'installments': 4},
                'biweekly': {'step_days': 15, 'installments': 2},
                'monthly': {'step_days': 30, 'installments': 1},
                '5_weeks': {'step_days': 7, 'installments': 5},
                '6_weeks': {'step_days': 7, 'installments': 6},
                '7_weeks': {'step_days': 7, 'installments': 7}
            }

            config = freq_config.get(record.payment_frequency)
            if not config:
                _logger.warning(f"No se encontró configuración de frecuencia para {record.payment_frequency} en préstamo {record.name}")
                continue

            # Ajuste de installments si se desea un número específico de pagos para las nuevas frecuencias.
            # Por ejemplo, si un préstamo de '5_weeks' debe tener 2 pagos, el 'installments' de arriba debería ser 2.
            # Aquí asumimos que cada una de estas nuevas frecuencias significa un único pago grande a esa periodicidad.
            # Si se desea múltiples pagos, el 'installments' en `freq_config` para '5_weeks', '6_weeks', '7_weeks'
            # debería ajustarse según el número deseado de pagos.
            num_installments = config['installments']

            current_payment_date = record.start_date
            if not isinstance(current_payment_date, date):
                current_payment_date = fields.Date.to_date(current_payment_date)

            for i in range(num_installments):
                # Calcular la fecha del próximo pago de capital
                if i == 0:
                    # Para el primer pago, la fecha se calcula a partir de start_date
                    next_capital_date = current_payment_date + timedelta(days=config['step_days'])
                else:
                    # Para los pagos subsiguientes, la fecha se calcula a partir del pago anterior
                    next_capital_date = current_payment_date + timedelta(days=config['step_days'])

                capital_payment_date = record._next_valid_payment_date(next_capital_date)

                # Si es mensual, quincenal, o las nuevas frecuencias (donde se podría separar capital e interés)
                # Ojo: la lógica original de `_generate_payments` para 'biweekly' y 'monthly' creaba pagos separados para capital y profit.
                # Si las nuevas frecuencias deben manejar el pago como uno solo (capital + profit),
                # la lógica debe ser la del `else`. Si deben ser separados, se necesita ajustar.
                # Por simplicidad y consistencia con las nuevas frecuencias, las tratamos como un pago único.
                if record.payment_frequency in ('biweekly', 'monthly'):
                    # Lógica para pagos separados de interés y capital
                    current_interest_payment_date = record.interest_payment_date
                    if not isinstance(current_interest_payment_date, date):
                        current_interest_payment_date = fields.Date.to_date(current_interest_payment_date)

                    interest_payment_date = record._next_valid_payment_date(current_interest_payment_date)

                    record.env['loan.payment'].create({
                        'loan_id': record.id,
                        'payment_date': interest_payment_date,
                        'loan_profit': record.profit / num_installments,
                        'payment_status': 'pending',
                    })

                    record.env['loan.payment'].create({
                        'loan_id': record.id,
                        'payment_date': capital_payment_date,
                        'loan_capital': record.loan_amount / num_installments,
                        'payment_status': 'pending',
                    })
                    # Para el próximo ciclo, la fecha de inicio del cálculo del siguiente pago de interés podría avanzar
                    # Aquí asumo que interest_payment_date se actualiza para el siguiente ciclo si es necesario
                    if record.payment_frequency == 'monthly':
                        record.interest_payment_date = interest_payment_date.replace(day=min(interest_payment_date.day, 28)) + timedelta(days=30)
                    elif record.payment_frequency == 'biweekly':
                        record.interest_payment_date = interest_payment_date + timedelta(days=15)
                else:
                    # Lógica para pagos combinados (capital + profit)
                    record.env['loan.payment'].create({
                        'loan_id': record.id,
                        'payment_date': capital_payment_date,
                        'payment_amount': record.total_amount / num_installments, # Esto asume que total_amount ya incluye el profit
                        'loan_capital': record.loan_amount / num_installments,
                        'loan_profit': record.profit / num_installments,
                        'payment_status': 'pending',
                    })
                current_payment_date = capital_payment_date # Actualiza la fecha para el próximo cálculo del pago

    @api.constrains('payment_period', 'payment_frequency')
    def _check_payment_consistency(self):
        """
        Valida la consistencia entre la modalidad del préstamo y la frecuencia de pagos.
        """
        for record in self:
            if record.payment_period == 'daily' and record.payment_frequency not in ['daily', 'weekly']:
                raise ValidationError("La frecuencia seleccionada no es válida para préstamos diarios.")
            elif record.payment_period == 'monthly' and record.payment_frequency not in ['biweekly', 'monthly', '5_weeks', '6_weeks', '7_weeks']:
                raise ValidationError("La frecuencia seleccionada no es válida para préstamos mensuales.")
            elif record.payment_period == 'group' and record.payment_frequency not in ['daily', 'weekly', 'biweekly', 'monthly', '5_weeks', '6_weeks', '7_weeks']:
                # Para préstamos grupales, permitir todas las frecuencias o definir las específicas si hay restricciones
                raise ValidationError("La frecuencia seleccionada no es válida para préstamos grupales.")


    @api.depends('loan_amount', 'interest_rate', 'real_interest_rate')
    def _compute_total_amount(self):
        """Calcula el monto total a retornar y la ganancia usando la tasa real si está disponible."""
        for record in self:
            if record.loan_amount <= 0:
                record.total_amount = 0.0
                record.profit = 0.0
                continue

            rate = record.real_interest_rate if record.real_interest_rate else record.interest_rate

            if rate < 0:
                rate = 0

            rate_decimal = rate

            profit = record.loan_amount * rate_decimal
            total_amount = record.loan_amount + profit

            record.profit = profit
            record.total_amount = total_amount

    @api.depends('total_amount', 'payment_parts')
    def _compute_payment_amount(self):
        """Calcula el monto por pago."""
        for record in self:
            record.payment_amount = record.total_amount / record.payment_parts if record.payment_parts > 0 else 0.0

    @api.depends('start_date', 'payment_period')
    def _compute_first_payment_date(self):
        """Calcula la fecha del primer pago."""
        for record in self:
            if record.start_date:
                if record.payment_period == 'daily':
                    record.first_payment_date = self._next_valid_payment_date(record.start_date + timedelta(days=1))
                elif record.payment_period in ('monthly', 'group'):
                    # La fecha del primer abono para mensual y grupal se mantiene igual,
                    # pero la generación de pagos en _generate_payments se encargará de las frecuencias.
                    record.first_payment_date = self._next_valid_payment_date(record.start_date + timedelta(days=30))
            else:
                record.first_payment_date = False

    @api.depends('start_date', 'payment_parts', 'payment_period', 'payment_frequency')
    def _compute_due_date(self):
        """Calcula la fecha de vencimiento basada en el número de pagos y el tipo de periodo, incluyendo las nuevas frecuencias."""
        for record in self:
            if record.start_date and record.payment_parts > 0:
                if record.payment_frequency == 'daily':
                    record.due_date = record.start_date + timedelta(days=record.payment_parts)
                elif record.payment_frequency == 'weekly':
                    record.due_date = record.start_date + timedelta(weeks=record.payment_parts)
                elif record.payment_frequency == 'biweekly':
                    record.due_date = record.start_date + timedelta(weeks=record.payment_parts * 2)
                elif record.payment_frequency == 'monthly':
                    # Simplificación, para ser más precisos se podría usar dateutil.relativedelta
                    record.due_date = record.start_date + timedelta(days=record.payment_parts * 30)
                elif record.payment_frequency == '5_weeks':
                    record.due_date = record.start_date + timedelta(weeks=record.payment_parts * 5)
                elif record.payment_frequency == '6_weeks':
                    record.due_date = record.start_date + timedelta(weeks=record.payment_parts * 6)
                elif record.payment_frequency == '7_weeks':
                    record.due_date = record.start_date + timedelta(weeks=record.payment_parts * 7)
                else:
                    record.due_date = False # En caso de una frecuencia no manejada
            else:
                record.due_date = False

    def update_all_current_due(self):
        """Método que busca todos los préstamos y fuerza el cálculo de current_due."""
        all_loans = self.search([])
        all_loans._compute_current_due()
        return True

    @api.depends(
        'payment_ids.paid_amount',
        'payment_ids.paid_amount_cash',
        'payment_ids.paid_amount_transferencia',
        'payment_ids.interest_paid',
        'payment_ids.interest_paid_cash',
        'payment_ids.interest_paid_transferencia',
        'payment_ids.capital_paid',
        'payment_ids.capital_paid_cash',
        'payment_ids.capital_paid_transferencia',
        'total_amount',
    )
    def _compute_current_due(self):
        """Resta del total_amount la suma de todo lo pagado en todas las cuotas."""
        for loan in self:
            total_paid = 0.0
            for p in loan.payment_ids:  # Ahora procesa TODOS los pagos, sin importar su estado
                total_paid += (
                    (p.paid_amount or 0.0)
                    + (p.paid_amount_cash or 0.0)
                    + (p.paid_amount_transferencia or 0.0)
                    + (p.interest_paid or 0.0)
                    + (p.interest_paid_cash or 0.0)
                    + (p.interest_paid_transferencia or 0.0)
                    + (p.capital_paid or 0.0)
                    + (p.capital_paid_cash or 0.0)
                    + (p.capital_paid_transferencia or 0.0)
                )
            loan.current_due = loan.total_amount - total_paid


    @api.depends('current_due')
    def _compute_loan_status(self):
        """Determina si el préstamo está culminado o pendiente."""
        for record in self:
            epsilon = 0.001
            if record.current_due <= epsilon:
                record.loan_status = 'completed'
            elif record.loan_type in ('refinanced', 'renewed'):
                    pass # Mantiene el estado de refinanciado o renovado
            else:
                record.loan_status = 'pending'

    # --- Métodos de Acción para Modales de Pago ---

    def action_open_payment_modal(self):
        """Abre la ventana modal para gestionar los pagos del préstamo (general)."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gestionar Pagos',
            'res_model': 'loan.payment',
            'view_mode': 'tree,form',
            'target': 'new',
            'domain': [('loan_id', '=', self.id)],
            'context': {'default_loan_id': self.id},
        }

    def action_print_report(self):
        """Genera el informe PDF para el préstamo."""
        return self.env.ref('prestamov3.loan_report_action').report_action(self)

    def action_open_payment_modal_daily(self):
        """Abrir la ventana modal para pagos diarios del préstamo."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gestionar Pagos Diarios',
            'res_model': 'loan.payment',
            'view_mode': 'tree,pivot',
            'views': [(self.env.ref('prestamov3.view_payment_tree_daily').id, 'tree'), (self.env.ref('prestamov3.view_payment_pivot_daily').id, 'pivot')],
            'target': 'new',
            'domain': [('loan_id', '=', self.id), ('loan_id.payment_period', '=', 'daily')],
            'context': {
                'default_loan_id': self.id,
                'payment_period': 'daily',
            },
        }

    def action_open_payment_modal_monthly(self):
        """Abrir la ventana modal para pagos mensuales del préstamo."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gestionar Pagos Mensuales',
            'res_model': 'loan.payment',
            'view_mode': 'tree,pivot',
            'views': [(self.env.ref('prestamov3.view_payment_tree_daily').id, 'tree'), (self.env.ref('prestamov3.view_payment_pivot_daily').id, 'pivot')],
            'target': 'new',
            'domain': [('loan_id', '=', self.id), ('loan_id.payment_period', '=', 'monthly')],
            'context': {
                'default_loan_id': self.id,
                'payment_period': 'monthly',
            },
        }

    def action_open_payment_modal_group(self):
        """Abrir la ventana modal para pagos grupales del préstamo."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gestionar Pagos Grupales',
            'res_model': 'loan.payment',
            'view_mode': 'tree,pivot',
            'views': [(self.env.ref('prestamov3.view_payment_tree_group').id, 'tree'), (self.env.ref('prestamov3.view_payment_pivot_group').id, 'pivot')],
            'target': 'new',
            'domain': [('loan_id', '=', self.id), ('loan_id.payment_period', '=', 'group')],
            'context': {
                'default_loan_id': self.id,
                'payment_period': 'group',
            },
        }