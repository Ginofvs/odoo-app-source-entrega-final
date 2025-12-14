from datetime import timedelta
from odoo import models, fields, api

class LoanCollectionProgress(models.Model):
    _name = 'loan.collection.progress'
    _description = 'Avance de Cobranza'

    date_start = fields.Date(string="Fecha Inicio", required=True)
    date_end = fields.Date(string="Fecha Fin", required=True)

    loan_type = fields.Selection([
        ('daily', 'Préstamos Diarios'),
        ('monthly', 'Préstamos Mensuales')
    ], string="Tipo de Préstamo", required=True)

    total_due = fields.Float(string='A cobrar', compute='_compute_collection_progress', store=True)
    collected_cash = fields.Float(string='Efectivo', compute='_compute_collection_progress', store=True)
    collected_deposits = fields.Float(string='Depósitos', compute='_compute_collection_progress', store=True)
    total_collected = fields.Float(string='Total Cobrado', compute='_compute_collection_progress', store=True)
    progress_percentage = fields.Float(string='Avance %', compute='_compute_collection_progress', store=True)
    remaining_percentage = fields.Float(string='Restante %', compute='_compute_collection_progress', store=True)

    @api.depends('date_start', 'date_end', 'loan_type')
    def _compute_collection_progress(self):
        for record in self:
            if not record.date_start or not record.date_end or not record.loan_type:
                record.total_due = 0.0
                record.collected_cash = 0.0
                record.collected_deposits = 0.0
                record.total_collected = 0.0
                record.progress_percentage = 0.0
                record.remaining_percentage = 100.0
                continue  # Salta al siguiente registro si no hay fechas o tipo de préstamo

            # Buscar los pagos en el rango de fechas
            domain = [('payment_date', '>=', record.date_start),
                    ('payment_date', '<=', record.date_end)]

            payments = self.env['loan.payment'].search(domain)

            if record.loan_type == 'daily':
                # Filtrar solo préstamos diarios
                daily_payments = payments.filtered(lambda p: p.loan_id.payment_period == 'daily')
                total_due = sum(daily_payments.mapped('payment_amount'))
                collected_cash = sum(daily_payments.filtered(lambda p: p.payment_met == 'cash').mapped('paid_amount'))
                collected_deposits = sum(daily_payments.filtered(lambda p: p.payment_met != 'cash').mapped('paid_amount'))
            else:
                # Filtrar solo préstamos mensuales
                monthly_payments = payments.filtered(lambda p: p.loan_id.payment_period == 'monthly')
                total_due = sum(monthly_payments.mapped('payment_amount'))
                collected_cash = sum(monthly_payments.filtered(lambda p: p.payment_met == 'cash').mapped('monthly_total_due'))
                collected_deposits = sum(monthly_payments.filtered(lambda p: p.payment_met != 'cash').mapped('monthly_total_due'))

            total_collected = collected_cash + collected_deposits

            record.total_due = total_due
            record.collected_cash = collected_cash
            record.collected_deposits = collected_deposits
            record.total_collected = total_collected
            record.progress_percentage = (total_collected / total_due * 100) if total_due else 0.0
            record.remaining_percentage = 100 - record.progress_percentage
