from odoo import _, models, fields, api
from datetime import datetime
import pytz
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class LoanPayment(models.Model):
    _name = 'loan.payment'
    _description = 'Pagos Relacionados con el Préstamo'

    # Relación con el préstamo
    loan_id = fields.Many2one(
        'loan.management',
        string="Préstamo",
        required=True,
        ondelete="cascade"
    )
    # Campos relacionados del cliente y préstamo
    partner_id = fields.Many2one(
        related='loan_id.partner_id',
        string="Cliente (DNI/RUC)",
        readonly=True,
        store=True
    )
    partner_address = fields.Char(
        related='loan_id.partner_address',
        string="Dirección",
        readonly=True,
        store=True
    )
    name = fields.Char(
        related='loan_id.name',
        string="Número de Préstamo",
        readonly=True,
        store=True
    )
    partner_salesperson = fields.Many2one(
        related='loan_id.partner_salesperson',
        string="Gestor Asignado",
        readonly=True,
        store=True
    )
    loan_amount = fields.Float(
        related='loan_id.loan_amount',
        string="Monto del Préstamo",
        readonly=True,
        store=True
    )
    total_amount = fields.Float(
        related='loan_id.total_amount',
        string="Monto Total a Retornar",
        readonly=True,
        store=True
    )
    paid_amount_total = fields.Float(
        string="Saldo Pagado",
        compute='_compute_paid_and_due',
        readonly=True,
        store=True
    )

    # Campos del pago
    payment_date = fields.Date(
        string="Fecha de Pago Programada",
        required=True,
    )
    actual_payment_date = fields.Date(
        string="Fecha de Pago Real",
        default=fields.Date.context_today,  # Campo editable que inicia con la fecha actual
    )
    payment_amount = fields.Float(
        string="Monto Esperado",
        required=False,
    )
    paid_amount = fields.Float(
        string="Monto Diario Total",
        required=False
    )
     # Campos relacionados para mostrar valores del préstamo
    loan_profit = fields.Float(string="Interés", store=True, readonly=True)
    loan_capital = fields.Float(string="Capital", store=True, readonly=True)
    interest_paid = fields.Float(
        string="Interés Pagado",
        required=False
    )
    capital_paid = fields.Float(
        string="Capital Pagado",
        required=False
    )
    observations = fields.Text(
        string="Observaciones",
        help="Notas relacionadas con el pago, como justificaciones de retrasos."
    )

    # Estado del pago
    payment_status = fields.Selection([
        ('pending', 'Pendiente'),
        ('partial', 'Parcial'),
        ('paid', 'Pagado'),
        ('overpaid', 'Excedido')
    ],
        string="Estado del Pago",
        compute='_compute_payment_status',
        store=True,
        default='pending'
    )

    payment_met = fields.Selection([
        ('cash', 'Efectivo'),
        ('bbva', 'BBVA - Transferencia'),
        ('interbank', 'INTERBANK - Transferencia'),
        ('bcn', 'Banco de la Nación  - Transferencia'),
        ('plin', 'Plin'),
        ('yape', 'Yape'),
        ('mixto', 'Mixto'),
    ],
        string="Método de pago", store=True
    )

    date_status = fields.Selection([
        ('early', 'Pago Anticipado'),
        ('on_time', 'Pago Puntual'),
        ('late', 'Pago Retrasado')
    ],
        string="Estatus de Fecha",
        compute='_compute_date_status',
        store=True
    )
    
    payment_period = fields.Selection(
    related='loan_id.payment_period',
    string="Tipo de Periodo",
    store=True,
    readonly=True,
    )

    monthly_total_due = fields.Float(
        string="Monto Mensual Total",
        compute="_compute_monthly_total_due",
        store=True
    )

     # Campos nuevos para pagos diarios (mixto)
    paid_amount_cash = fields.Float(string="Monto Pagado en Efectivo")
    paid_amount_transferencia = fields.Float(string="Monto Pagado por Transferencia")

    # Campos nuevos para pagos mensuales (mixto)
    interest_paid_cash = fields.Float(string="Interés Pagado en Efectivo")
    interest_paid_transferencia = fields.Float(string="Interés Pagado por Transferencia")
    capital_paid_cash = fields.Float(string="Capital Pagado en Efectivo")
    capital_paid_transferencia = fields.Float(string="Capital Pagado por Transferencia")

    # Campos dependientes, para el total pagado
    total_paid_cash = fields.Float(compute='_compute_total_paid_cash', store=True, string="Total Pagado en Efectivo")
    total_paid_transferencia = fields.Float(compute='_compute_total_paid_transferencia', store=True, string="Total Pagado por Transferencia")
    total_paid = fields.Float(compute='_compute_total_paid', store=True, string="Total Pagado")
    
    @api.depends('paid_amount_cash', 'paid_amount_transferencia')
    def _compute_total_paid_cash(self):
        for record in self:
            record.total_paid_cash = record.paid_amount_cash + record.interest_paid_cash + record.capital_paid_cash

    @api.depends('paid_amount_transferencia', 'paid_amount_cash')
    def _compute_total_paid_transferencia(self):
        for record in self:
            record.total_paid_transferencia = record.paid_amount_transferencia + record.interest_paid_transferencia + record.capital_paid_transferencia

    @api.depends('total_paid_cash', 'total_paid_transferencia')
    def _compute_total_paid(self):
        for record in self:
            record.total_paid = record.total_paid_cash + record.total_paid_transferencia

    def _get_or_create_alert_channel(self):
        """Obtiene o crea un canal llamado 'Notificaciones y Alertas'."""
        channel = self.env['discuss.channel'].search([('name', '=', 'Notificaciones y Alertas')], limit=1)
        if not channel:
            channel = self.env['discuss.channel'].create({
                'name': 'Notificaciones y Alertas',
                'channel_type': 'channel',  # Tipo de canal estándar
            })
        return channel

    @api.depends('interest_paid', 'capital_paid', 'payment_period')
    def _compute_monthly_total_due(self):
        """Calcula el monto total a pagar para préstamos mensuales."""
        for record in self:
            if record.payment_period == 'monthly':
                record.monthly_total_due = record.interest_paid + record.capital_paid
            else:
                record.monthly_total_due = 0.0

    @api.depends(
    'payment_amount','paid_amount','interest_paid','capital_paid','paid_amount_cash','paid_amount_transferencia','interest_paid_cash','interest_paid_transferencia','capital_paid_cash','capital_paid_transferencia')
    def _compute_payment_status(self):
        """Determina el estado del pago basado en el monto pagado, interés pagado, capital pagado, y envía un mensaje al canal."""
        
        for record in self:
            if record.payment_met == 'mixto':
                # Si el método de pago es mixto, se suman los montos de efectivo y transferencia
                total_paid = (
                    record.paid_amount_cash + 
                    record.paid_amount_transferencia + 
                    record.interest_paid_cash + 
                    record.interest_paid_transferencia + 
                    record.capital_paid_cash + 
                    record.capital_paid_transferencia
                )
            else:
                # Si no es mixto, se usa la lógica tradicional
                total_paid = (
                    record.paid_amount + 
                    record.interest_paid + 
                    record.capital_paid
                )
            
            # Se usa el mismo mapeo de estados pero ahora considerando total_paid
            if total_paid == 0.0:
                record.payment_status = 'pending'
            elif total_paid < record.payment_amount:
                record.payment_status = 'partial'
            elif total_paid == record.payment_amount:
                record.payment_status = 'paid'
            elif total_paid > record.payment_amount:
                record.payment_status = 'overpaid'


    def action_delete_payment(self):
        """ Elimina solo el pago después de la confirmación del modal """
        for record in self:
            record.unlink()  # Elimina el pago
 

    @api.depends('payment_date', 'actual_payment_date')
    def _compute_date_status(self):
        """Determina si el pago fue anticipado, puntual o retrasado y envía un mensaje al canal."""
        # Diccionario de mapeo para estados de fecha legibles
        DATE_STATUS_MAPPING = {
            'early': 'Anticipado',
            'on_time': 'Puntual',
            'late': 'Retrasado',
        }
        channel = self._get_or_create_alert_channel()  # Obtener o crear el canal
        processed_records = set()  # Para rastrear los registros ya procesados

        for record in self:
            if record.id in processed_records:
                continue  # Evitar procesar el mismo registro más de una vez
            previous_status = record.date_status
            if record.payment_date and record.actual_payment_date:
                if record.actual_payment_date < record.payment_date:
                    record.date_status = 'early'
                elif record.actual_payment_date == record.payment_date:
                    record.date_status = 'on_time'
                else:
                    record.date_status = 'late'
            else:
                record.date_status = False

            # Enviar mensaje solo si el estado es 'late'
            if record.date_status == 'late' and previous_status != 'late':
                readable_status = DATE_STATUS_MAPPING.get(record.date_status, record.date_status)
                channel.message_post(
                    body=f"El estado de fecha del pago {record.name} ha cambiado a {readable_status}.",
                    author_id=self.env.ref('base.partner_root').id,
                    subject='Pago en estado retrasado',
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment',
                )
            processed_records.add(record.id)


    @api.depends('paid_amount',
             'paid_amount_cash',
             'paid_amount_transferencia',
             'interest_paid',
             'interest_paid_cash',
             'interest_paid_transferencia',
             'capital_paid',
             'capital_paid_cash',
             'capital_paid_transferencia',
            'payment_met')
    def _compute_paid_and_due(self):
        """Calcula el saldo pagado y el monto adeudado considerando los períodos de pago."""
        for record in self:
            # Inicialización de variables
            total_interest_paid = 0.0
            total_capital_paid = 0.0
            total_paid = 0.0

            # Filtra los pagos según la frecuencia
            if record.loan_id.payment_period == 'daily':
                payments = record.loan_id.payment_ids
            elif record.loan_id.payment_period == 'monthly':
                payments = record.loan_id.payment_ids.filtered(lambda p: p.loan_id == record.loan_id)
            else:
                payments = []

            # Suma los pagos considerando si es mixto o no
            if payments:
                for payment in payments:
                    if payment.payment_met == 'mixto':
                        _logger.info( "Es un pago mixto owo")
                        # Si el pago es mixto, sumamos los pagos tanto de efectivo como de transferencia
                        total_interest_paid += payment.interest_paid_cash + payment.interest_paid_transferencia
                        total_capital_paid += payment.capital_paid_cash + payment.capital_paid_transferencia
                        total_paid += payment.paid_amount_cash + payment.paid_amount_transferencia  # Sumar los montos

                    else:
                        total_interest_paid += payment.interest_paid
                        total_capital_paid += payment.capital_paid
                        total_paid += payment.paid_amount  # Si no es mixto, sumar solo el monto pagado general

            # Calcula el total pagado y el adeudado
            record.paid_amount_total = total_interest_paid + total_capital_paid + total_paid # Esto ahora es la suma total de interés y capital




    def action_cancel(self):
        """Cerrar el modal sin realizar acciones adicionales."""
        return {'type': 'ir.actions.act_window_close'}

    def action_add_extra_payment(self):
        """Agregar un pago extra al préstamo actual."""
        if not self.loan_id:
            raise ValueError("No se puede agregar un pago extra si no hay un préstamo relacionado.")
        self.env['loan.payment'].create({
            'loan_id': self.loan_id.id,
            'payment_date': fields.Date.context_today(self),
            'payment_amount': 0.0,
            'observations': 'Pago extra agregado manualmente.'
        })
        return True

    @api.model
    def get_local_today(self):
        # Definir la zona horaria de Lima (GMT-5)
        lima_tz = pytz.timezone("America/Lima")
        
        # Obtener la fecha y hora actual en UTC y convertirla a la zona horaria de Lima
        utc_now = datetime.now(pytz.utc)  # Hora en UTC
        local_now = utc_now.astimezone(lima_tz)  # Convertir a la zona horaria de Lima
        
        # Retornar solo la fecha sin la hora
        return local_now.date()
    
    @api.model
    def write(self, vals):
        # 0) Cada vez que escribimos, fijamos actual_payment_date a hoy
        vals = vals.copy()
        vals['actual_payment_date'] = self.get_local_today()

        # 1) Validación de payment_met obligatorio
        for payment in self:
            new_met = vals.get('payment_met', payment.payment_met)
            if not new_met:
                raise UserError("Debes especificar un método de pago (payment_met).")

        # 2) Validar que los campos de pago mixto sólo cambien si new_met == 'mixto'
        mixto_campos = [
            'paid_amount_cash', 'paid_amount_transferencia',
            'interest_paid_cash', 'interest_paid_transferencia',
            'capital_paid_cash',  'capital_paid_transferencia',
        ]
        for payment in self:
            new_met = vals.get('payment_met', payment.payment_met)
            if new_met != 'mixto' and any(f in vals for f in mixto_campos):
                raise UserError("Sólo puedes modificar los campos de pago mixto si el método es 'Mixto'.")

        # 3) Ejecutar la escritura
        res = super().write(vals)

        # 4) Registrar movimientos en la caja según tipo de pago y período
        for payment in self:
            # Debug: Verificar si hay montos para registrar
            montos_campos = [
                'paid_amount', 'interest_paid', 'capital_paid',
                'paid_amount_cash', 'paid_amount_transferencia',
                'interest_paid_cash', 'interest_paid_transferencia',
                'capital_paid_cash', 'capital_paid_transferencia'
            ]
            
            # Verificar si hay montos nuevos en vals
            hay_montos_nuevos = any(vals.get(field, 0) > 0 for field in montos_campos)
            
            _logger.info(f"Pago {payment.id} - Préstamo: {payment.loan_id.name} - Período: {payment.loan_id.payment_period}")
            _logger.info(f"Hay montos nuevos: {hay_montos_nuevos}")
            _logger.info(f"Vals recibidos: {vals}")
            
            # Solo registrar si hay montos nuevos
            if not hay_montos_nuevos:
                _logger.info(f"No hay montos nuevos para registrar en caja para pago {payment.id}")
                continue
                
            # elegir caja diaria o mensual - CORREGIDO: grupal va a diaria
            if payment.loan_id.payment_period == 'monthly':
                caja_tipo = 'mensual'
            else:
                caja_tipo = 'diaria'  # daily, group, y otros van a diaria
                
            caja = self.env['mi_modulo.caja'].search([('tipo_caja','=',caja_tipo)], limit=1)
            if not caja:
                raise UserError(f"No existe caja de tipo '{caja_tipo}'.")

            _logger.info(f"Registrando en caja tipo: {caja_tipo}")

            # si es mixto, creamos dos movimientos (efectivo + transferencia)
            if payment.payment_met == 'mixto':
                # monto efectivo
                if payment.loan_id.payment_period == 'daily':
                    monto_ef = payment.paid_amount_cash
                    monto_tr = payment.paid_amount_transferencia
                else:  # mensual mixto suma capital+interés en cada canal
                    monto_ef = payment.interest_paid_cash + payment.capital_paid_cash
                    monto_tr = payment.interest_paid_transferencia + payment.capital_paid_transferencia

                _logger.info(f"Pago mixto - Efectivo: {monto_ef}, Transferencia: {monto_tr}")

                if monto_ef > 0:
                    caja.movimientos_ids.create({
                        'caja_id': caja.id,
                        'fecha': payment.actual_payment_date,
                        'monto': monto_ef,
                        'tipo': 'ingreso_efectivo',
                        'referencia': f"Ingreso Efectivo - {payment.loan_id.name or ''}",
                    })
                    _logger.info(f"Movimiento efectivo creado: {monto_ef}")
                if monto_tr > 0:
                    caja.movimientos_ids.create({
                        'caja_id': caja.id,
                        'fecha': payment.actual_payment_date,
                        'monto': monto_tr,
                        'tipo': 'ingreso_transferencia',
                        'referencia': f"Ingreso Transferencia - {payment.loan_id.name or ''}",
                    })
                    _logger.info(f"Movimiento transferencia creado: {monto_tr}")
                continue  # ya procesamos este pago

            # para pagos no mixtos, determinamos tipo de movimiento
            if payment.payment_met == 'cash':
                movimiento_tipo = 'ingreso_efectivo'
                referencia_met = "Efectivo"
            else:
                movimiento_tipo = 'ingreso_transferencia'
                referencia_met = "Transferencia"

            # calculamos el monto a ingresar - CORREGIDO: para grupal usar paid_amount
            if payment.loan_id.payment_period == 'monthly':
                monto = payment.interest_paid + payment.capital_paid
            else:
                # Para daily, group y otros períodos usar paid_amount
                monto = payment.paid_amount

            _logger.info(f"Pago no mixto - Método: {payment.payment_met}, Monto: {monto}")
            _logger.info(f"Período: {payment.loan_id.payment_period}, paid_amount: {payment.paid_amount}, interest_paid: {payment.interest_paid}, capital_paid: {payment.capital_paid}")

            if monto and monto > 0:
                caja.movimientos_ids.create({
                    'caja_id': caja.id,
                    'fecha': payment.actual_payment_date,
                    'monto': monto,
                    'tipo': movimiento_tipo,
                    'referencia': f"Ingreso {referencia_met} - {payment.loan_id.name or ''}",
                })
                _logger.info(f"Movimiento {movimiento_tipo} creado: {monto}")
            else:
                _logger.info(f"No hay monto para registrar en caja")

        return res